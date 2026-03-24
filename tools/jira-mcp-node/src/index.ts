#!/usr/bin/env node

/**
 * Jira MCP Server v1.0.0
 *
 * Comprehensive Jira integration for Claude Code with:
 * - Native Markdown → ADF conversion (no external skill needed)
 * - File/image upload support
 * - Full Synapse test management
 * - Retry logic with exponential backoff
 * - Configurable region mappings
 */

import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
  Tool,
} from "@modelcontextprotocol/sdk/types.js";
import axios, { AxiosInstance, AxiosError, AxiosRequestConfig } from "axios";
import FormData from "form-data";
import * as fs from "fs";
import * as path from "path";

// ============================================================================
// Section 1: Configuration & Types
// ============================================================================

interface JiraConfig {
  baseUrl: string;
  apiVersion: string;
  timeout: number;
  maxRetries: number;
  authHeader: string;
  regionMap: Record<string, { field: string; values: Record<string, string> }>;
}

interface AdfMark {
  type: string;
  attrs?: Record<string, any>;
}

interface AdfNode {
  type: string;
  attrs?: Record<string, any>;
  content?: AdfNode[];
  text?: string;
  marks?: AdfMark[];
}

interface AdfDocument {
  version: 1;
  type: "doc";
  content: AdfNode[];
}

interface ToolResponse {
  [key: string]: unknown;
  content: Array<{ type: "text"; text: string }>;
  isError?: boolean;
}

// Read environment variables
const JIRA_BASE_URL = process.env.JIRA_BASE_URL;
const JIRA_API_VERSION = process.env.JIRA_API_VERSION || "2";
const JIRA_BEARER_TOKEN = process.env.JIRA_BEARER_TOKEN;
const JIRA_EMAIL = process.env.JIRA_EMAIL;
const JIRA_API_TOKEN = process.env.JIRA_API_TOKEN;
const JIRA_TIMEOUT = parseInt(process.env.JIRA_TIMEOUT || "30000", 10);
const JIRA_MAX_RETRIES = parseInt(process.env.JIRA_MAX_RETRIES || "3", 10);

let regionMap: Record<string, { field: string; values: Record<string, string> }> = {};
try {
  if (process.env.JIRA_REGION_MAP) {
    regionMap = JSON.parse(process.env.JIRA_REGION_MAP);
  }
} catch {
  console.error("Warning: JIRA_REGION_MAP is not valid JSON, ignoring.");
}

// Validate required config
if (!JIRA_BASE_URL) {
  console.error("Error: JIRA_BASE_URL environment variable is required.");
  process.exit(1);
}

let authHeader: string;
if (JIRA_BEARER_TOKEN) {
  authHeader = `Bearer ${JIRA_BEARER_TOKEN}`;
  console.error("Using Jira Server/Data Center authentication (Bearer token)");
} else if (JIRA_EMAIL && JIRA_API_TOKEN) {
  const basicAuth = Buffer.from(`${JIRA_EMAIL}:${JIRA_API_TOKEN}`).toString("base64");
  authHeader = `Basic ${basicAuth}`;
  console.error("Using Jira Cloud authentication (Basic auth)");
} else {
  console.error(
    "Error: Authentication credentials required.\n" +
    "For Jira Server/Data Center: Set JIRA_BEARER_TOKEN\n" +
    "For Jira Cloud: Set JIRA_EMAIL and JIRA_API_TOKEN"
  );
  process.exit(1);
}

const config: JiraConfig = {
  baseUrl: JIRA_BASE_URL,
  apiVersion: JIRA_API_VERSION,
  timeout: JIRA_TIMEOUT,
  maxRetries: JIRA_MAX_RETRIES,
  authHeader,
  regionMap,
};

// ============================================================================
// Section 2: JiraClient Class
// ============================================================================

class JiraClient {
  private restClient: AxiosInstance;
  private baseClient: AxiosInstance;
  private config: JiraConfig;

  constructor(config: JiraConfig) {
    this.config = config;

    // Client for REST API endpoints (/rest/api/X/...)
    this.restClient = axios.create({
      baseURL: `${config.baseUrl}/rest/api/${config.apiVersion}`,
      headers: {
        Authorization: config.authHeader,
        "Content-Type": "application/json",
      },
      timeout: config.timeout,
    });

    // Client for non-REST API endpoints (Synapse, Agile, etc.)
    this.baseClient = axios.create({
      baseURL: config.baseUrl,
      headers: {
        Authorization: config.authHeader,
        "Content-Type": "application/json",
      },
      timeout: config.timeout,
    });
  }

  private async requestWithRetry<T>(
    fn: () => Promise<T>,
    attempt: number = 0
  ): Promise<T> {
    try {
      return await fn();
    } catch (error) {
      const axiosErr = error as AxiosError;
      const status = axiosErr.response?.status;
      const isRetryable =
        status === 429 ||
        status === 503 ||
        axiosErr.code === "ECONNRESET" ||
        axiosErr.code === "ETIMEDOUT" ||
        axiosErr.code === "ENOTFOUND";

      if (isRetryable && attempt < this.config.maxRetries) {
        let delay: number;
        if (status === 429) {
          const retryAfter = axiosErr.response?.headers?.["retry-after"];
          delay = retryAfter
            ? parseInt(retryAfter, 10) * 1000
            : Math.min(Math.pow(2, attempt) * 1000 + Math.random() * 1000, 30000);
        } else {
          delay = Math.min(Math.pow(2, attempt) * 1000 + Math.random() * 1000, 30000);
        }

        console.error(
          `Retrying request (attempt ${attempt + 1}/${this.config.maxRetries}) after ${Math.round(delay)}ms...`
        );
        await new Promise((resolve) => setTimeout(resolve, delay));
        return this.requestWithRetry(fn, attempt + 1);
      }
      throw error;
    }
  }

  async get(path: string, params?: Record<string, any>) {
    return this.requestWithRetry(() =>
      this.restClient.get(path, { params })
    );
  }

  async post(path: string, data?: any, headers?: Record<string, string>) {
    return this.requestWithRetry(() =>
      this.restClient.post(path, data, headers ? { headers } : undefined)
    );
  }

  async put(path: string, data?: any) {
    return this.requestWithRetry(() =>
      this.restClient.put(path, data)
    );
  }

  async delete(path: string, params?: Record<string, any>) {
    return this.requestWithRetry(() =>
      this.restClient.delete(path, { params })
    );
  }

  async upload(path: string, formData: FormData) {
    return this.requestWithRetry(() =>
      this.restClient.post(path, formData, {
        headers: {
          ...formData.getHeaders(),
          Authorization: this.config.authHeader,
          "X-Atlassian-Token": "no-check",
        },
        maxContentLength: Infinity,
        maxBodyLength: Infinity,
      })
    );
  }

  // For Synapse and other non-REST API endpoints
  async baseGet(path: string, params?: Record<string, any>) {
    return this.requestWithRetry(() =>
      this.baseClient.get(path, { params })
    );
  }

  async basePost(path: string, data?: any) {
    return this.requestWithRetry(() =>
      this.baseClient.post(path, data)
    );
  }

  async basePut(path: string, data?: any) {
    return this.requestWithRetry(() =>
      this.baseClient.put(path, data)
    );
  }

  async baseDelete(path: string, params?: Record<string, any>) {
    return this.requestWithRetry(() =>
      this.baseClient.delete(path, { params })
    );
  }

  // For downloading files with arraybuffer response
  async download(url: string): Promise<Buffer> {
    const response = await this.requestWithRetry(() =>
      axios.get(url, {
        headers: { Authorization: this.config.authHeader },
        responseType: "arraybuffer",
        timeout: this.config.timeout,
      })
    );
    return Buffer.from(response.data);
  }
}

// ============================================================================
// Section 3: MarkdownToAdfConverter Class
// ============================================================================

class MarkdownToAdfConverter {
  convert(markdown: string): AdfDocument {
    const lines = markdown.replace(/\r\n/g, "\n").replace(/\r/g, "\n").split("\n");
    const content = this.parseBlocks(lines, 0, lines.length);
    return { version: 1, type: "doc", content };
  }

  private parseBlocks(lines: string[], start: number, end: number): AdfNode[] {
    const nodes: AdfNode[] = [];
    let i = start;

    while (i < end) {
      const line = lines[i];

      // Skip empty lines
      if (!line.trim()) {
        i++;
        continue;
      }

      // Horizontal rule
      if (/^---+\s*$/.test(line.trim()) || /^\*\*\*+\s*$/.test(line.trim())) {
        nodes.push({ type: "rule" });
        i++;
        continue;
      }

      // Panel (:::info, :::warning, :::error, :::success, :::note)
      const panelMatch = line.trim().match(/^:::(info|warning|error|success|note)\s*$/);
      if (panelMatch) {
        const result = this.parsePanel(lines, i, end);
        nodes.push(result.node);
        i = result.endIndex;
        continue;
      }

      // Headings
      const headingMatch = line.match(/^(#{1,6})\s+(.+)$/);
      if (headingMatch) {
        nodes.push(this.parseHeading(headingMatch[1].length, headingMatch[2]));
        i++;
        continue;
      }

      // Code blocks
      if (line.trim().startsWith("```")) {
        const result = this.parseCodeBlock(lines, i, end);
        nodes.push(result.node);
        i = result.endIndex;
        continue;
      }

      // Tables
      if (line.includes("|") && i + 1 < end && lines[i + 1]?.includes("|")) {
        const result = this.parseTable(lines, i, end);
        if (result) {
          nodes.push(result.node);
          i = result.endIndex;
          continue;
        }
      }

      // Blockquotes
      if (line.trimStart().startsWith("> ") || line.trim() === ">") {
        const result = this.parseBlockquote(lines, i, end);
        nodes.push(result.node);
        i = result.endIndex;
        continue;
      }

      // Bullet lists
      if (/^(\s*)([-*+])\s+/.test(line)) {
        const result = this.parseList(lines, i, end, "bullet");
        nodes.push(result.node);
        i = result.endIndex;
        continue;
      }

      // Ordered lists
      if (/^(\s*)\d+\.\s+/.test(line)) {
        const result = this.parseList(lines, i, end, "ordered");
        nodes.push(result.node);
        i = result.endIndex;
        continue;
      }

      // Image on its own line: ![alt](url)
      const imageLineMatch = line.trim().match(/^!\[([^\]]*)\]\(([^)]+)\)\s*$/);
      if (imageLineMatch) {
        nodes.push({
          type: "mediaSingle",
          attrs: { layout: "center" },
          content: [
            {
              type: "media",
              attrs: {
                type: "external",
                url: imageLineMatch[2],
                alt: imageLineMatch[1] || undefined,
              },
            },
          ],
        });
        i++;
        continue;
      }

      // Regular paragraph
      nodes.push({
        type: "paragraph",
        content: this.parseInline(line),
      });
      i++;
    }

    return nodes;
  }

  private parseHeading(level: number, text: string): AdfNode {
    return {
      type: "heading",
      attrs: { level },
      content: this.parseInline(text),
    };
  }

  private parseCodeBlock(
    lines: string[],
    startIndex: number,
    end: number
  ): { node: AdfNode; endIndex: number } {
    const lang = lines[startIndex].trim().substring(3).trim();
    const codeLines: string[] = [];
    let i = startIndex + 1;

    while (i < end && !lines[i].trim().startsWith("```")) {
      codeLines.push(lines[i]);
      i++;
    }

    const node: AdfNode = {
      type: "codeBlock",
      attrs: lang ? { language: lang } : {},
      content: [{ type: "text", text: codeLines.join("\n") }],
    };

    return { node, endIndex: i + 1 }; // skip closing ```
  }

  private parseTable(
    lines: string[],
    startIndex: number,
    end: number
  ): { node: AdfNode; endIndex: number } | null {
    // Collect all table lines
    const tableLines: string[] = [];
    let i = startIndex;
    while (i < end && lines[i].includes("|") && lines[i].trim()) {
      tableLines.push(lines[i]);
      i++;
    }

    if (tableLines.length < 2) return null;

    // Find separator line (e.g., |---|---|)
    let separatorIndex = -1;
    for (let j = 0; j < tableLines.length; j++) {
      if (/^\|[\s:|-]+\|$/.test(tableLines[j].trim())) {
        separatorIndex = j;
        break;
      }
    }

    if (separatorIndex < 1) return null;

    const parseCells = (line: string): string[] => {
      return line
        .split("|")
        .slice(1, -1)
        .map((cell) => cell.trim());
    };

    const rows: AdfNode[] = [];

    // Header rows (everything before separator)
    for (let j = 0; j < separatorIndex; j++) {
      const cells = parseCells(tableLines[j]);
      rows.push({
        type: "tableRow",
        content: cells.map((cell) => ({
          type: "tableHeader",
          content: [{ type: "paragraph", content: this.parseInline(cell) }],
        })),
      });
    }

    // Data rows (everything after separator)
    for (let j = separatorIndex + 1; j < tableLines.length; j++) {
      const cells = parseCells(tableLines[j]);
      if (cells.length > 0) {
        rows.push({
          type: "tableRow",
          content: cells.map((cell) => ({
            type: "tableCell",
            content: [{ type: "paragraph", content: this.parseInline(cell) }],
          })),
        });
      }
    }

    return { node: { type: "table", content: rows }, endIndex: i };
  }

  private parseList(
    lines: string[],
    startIndex: number,
    end: number,
    listType: "bullet" | "ordered"
  ): { node: AdfNode; endIndex: number } {
    const items: AdfNode[] = [];
    let i = startIndex;

    // Determine the base indentation from the first line
    const baseIndentMatch = lines[startIndex].match(/^(\s*)/);
    const baseIndent = baseIndentMatch ? baseIndentMatch[1].length : 0;

    const itemPattern =
      listType === "bullet" ? /^(\s*)([-*+])\s+(.*)$/ : /^(\s*)\d+\.\s+(.*)$/;

    while (i < end) {
      const line = lines[i];
      if (!line.trim()) {
        // Empty line might end the list or be between items
        // Check if next non-empty line continues the list
        let nextNonEmpty = i + 1;
        while (nextNonEmpty < end && !lines[nextNonEmpty].trim()) {
          nextNonEmpty++;
        }
        if (nextNonEmpty < end && itemPattern.test(lines[nextNonEmpty])) {
          i = nextNonEmpty;
          continue;
        }
        break;
      }

      const match = line.match(itemPattern);
      if (!match) break;

      const indent = match[1].length;

      // If indented more than base, this belongs to a sub-list (handled recursively)
      if (indent > baseIndent) break;

      // If indented less than base, we've exited this list level
      if (indent < baseIndent) break;

      const itemText = listType === "bullet" ? match[3] : match[2];
      i++;

      // Check for nested list items
      const childNodes: AdfNode[] = [
        { type: "paragraph", content: this.parseInline(itemText) },
      ];

      // Look ahead for nested lists
      if (i < end) {
        const nextLine = lines[i];
        if (nextLine && nextLine.trim()) {
          const nextMatch = nextLine.match(/^(\s*)([-*+])\s+/);
          const nextOrderedMatch = nextLine.match(/^(\s*)\d+\.\s+/);
          const nextIndent = (nextMatch || nextOrderedMatch)?.[1]?.length ?? -1;

          if (nextIndent > baseIndent) {
            // Nested list
            const nestedType = nextMatch ? "bullet" : "ordered";
            const nested = this.parseList(lines, i, end, nestedType);
            childNodes.push(nested.node);
            i = nested.endIndex;
          }
        }
      }

      items.push({ type: "listItem", content: childNodes });
    }

    const nodeType = listType === "bullet" ? "bulletList" : "orderedList";
    return { node: { type: nodeType, content: items }, endIndex: i };
  }

  private parseBlockquote(
    lines: string[],
    startIndex: number,
    end: number
  ): { node: AdfNode; endIndex: number } {
    const quoteLines: string[] = [];
    let i = startIndex;

    while (i < end) {
      const line = lines[i];
      if (line.trimStart().startsWith("> ")) {
        quoteLines.push(line.trimStart().substring(2));
        i++;
      } else if (line.trim() === ">") {
        quoteLines.push("");
        i++;
      } else {
        break;
      }
    }

    const innerContent = this.parseBlocks(quoteLines, 0, quoteLines.length);
    // If no block content was parsed, wrap in a paragraph
    const content =
      innerContent.length > 0
        ? innerContent
        : [{ type: "paragraph" as const, content: [{ type: "text" as const, text: "" }] }];

    return {
      node: { type: "blockquote", content },
      endIndex: i,
    };
  }

  private parsePanel(
    lines: string[],
    startIndex: number,
    end: number
  ): { node: AdfNode; endIndex: number } {
    const match = lines[startIndex].trim().match(/^:::(info|warning|error|success|note)\s*$/);
    const panelType = match ? match[1] : "info";
    const panelLines: string[] = [];
    let i = startIndex + 1;

    while (i < end && lines[i].trim() !== ":::") {
      panelLines.push(lines[i]);
      i++;
    }

    // Skip closing :::
    if (i < end && lines[i].trim() === ":::") {
      i++;
    }

    const innerContent = this.parseBlocks(panelLines, 0, panelLines.length);
    const content =
      innerContent.length > 0
        ? innerContent
        : [{ type: "paragraph" as const, content: [{ type: "text" as const, text: "" }] }];

    return {
      node: {
        type: "panel",
        attrs: { panelType },
        content,
      },
      endIndex: i,
    };
  }

  parseInline(text: string): AdfNode[] {
    const nodes: AdfNode[] = [];
    let current = "";
    let i = 0;

    const flushCurrent = () => {
      if (current) {
        nodes.push({ type: "text", text: current });
        current = "";
      }
    };

    while (i < text.length) {
      // Image: ![alt](url)
      if (text[i] === "!" && text[i + 1] === "[") {
        const altEnd = text.indexOf("]", i + 2);
        if (altEnd !== -1 && text[altEnd + 1] === "(") {
          const urlEnd = text.indexOf(")", altEnd + 2);
          if (urlEnd !== -1) {
            flushCurrent();
            const alt = text.substring(i + 2, altEnd);
            const url = text.substring(altEnd + 2, urlEnd);
            nodes.push({
              type: "text",
              text: alt || url,
              marks: [{ type: "link", attrs: { href: url } }],
            });
            i = urlEnd + 1;
            continue;
          }
        }
      }

      // Link: [text](url)
      if (text[i] === "[") {
        const textEnd = text.indexOf("]", i + 1);
        if (textEnd !== -1 && text[textEnd + 1] === "(") {
          const urlEnd = text.indexOf(")", textEnd + 2);
          if (urlEnd !== -1) {
            flushCurrent();
            const linkText = text.substring(i + 1, textEnd);
            const href = text.substring(textEnd + 2, urlEnd);
            nodes.push({
              type: "text",
              text: linkText,
              marks: [{ type: "link", attrs: { href } }],
            });
            i = urlEnd + 1;
            continue;
          }
        }
      }

      // Strikethrough: ~~text~~
      if (text[i] === "~" && text[i + 1] === "~") {
        const endIdx = text.indexOf("~~", i + 2);
        if (endIdx !== -1) {
          flushCurrent();
          const inner = text.substring(i + 2, endIdx);
          nodes.push({
            type: "text",
            text: inner,
            marks: [{ type: "strike" }],
          });
          i = endIdx + 2;
          continue;
        }
      }

      // Bold: **text**
      if (text[i] === "*" && text[i + 1] === "*") {
        const endIdx = text.indexOf("**", i + 2);
        if (endIdx !== -1) {
          flushCurrent();
          const inner = text.substring(i + 2, endIdx);
          // Check for nested italic: ***text*** or **_text_**
          nodes.push({
            type: "text",
            text: inner,
            marks: [{ type: "strong" }],
          });
          i = endIdx + 2;
          continue;
        }
      }

      // Italic: *text* (but not **)
      if (
        text[i] === "*" &&
        text[i + 1] !== "*" &&
        (i === 0 || text[i - 1] !== "*")
      ) {
        const endIdx = text.indexOf("*", i + 1);
        if (endIdx !== -1 && text[endIdx + 1] !== "*") {
          flushCurrent();
          const inner = text.substring(i + 1, endIdx);
          nodes.push({
            type: "text",
            text: inner,
            marks: [{ type: "em" }],
          });
          i = endIdx + 1;
          continue;
        }
      }

      // Inline code: `text`
      if (text[i] === "`" && text.substring(i, i + 3) !== "```") {
        const endIdx = text.indexOf("`", i + 1);
        if (endIdx !== -1) {
          flushCurrent();
          nodes.push({
            type: "text",
            text: text.substring(i + 1, endIdx),
            marks: [{ type: "code" }],
          });
          i = endIdx + 1;
          continue;
        }
      }

      current += text[i];
      i++;
    }

    flushCurrent();
    return nodes.length > 0 ? nodes : [{ type: "text", text: "" }];
  }
}

// ============================================================================
// Section 4: SynapseClient Class
// ============================================================================

class SynapseClient {
  private client: JiraClient;
  private baseUrl: string;

  constructor(client: JiraClient, baseUrl: string) {
    this.client = client;
    this.baseUrl = baseUrl;
  }

  private synapsePath(path: string): string {
    return `/rest/synapse/latest${path}`;
  }

  // --- Test Plans ---

  async getTestPlanDetails(planId: string) {
    const [issue, members, cycles, info] = await Promise.allSettled([
      this.client.get(`/issue/${planId}`),
      this.client.baseGet(this.synapsePath(`/public/testPlan/${planId}/members`)),
      this.client.baseGet(this.synapsePath(`/public/testPlan/${planId}/cycles`)),
      this.client.baseGet(this.synapsePath(`/public/testPlan/${planId}/testPlanInformation`)),
    ]);

    const details: any = { testPlanId: planId };

    if (issue.status === "fulfilled") {
      const d = issue.value.data;
      details.issue = {
        key: d.key,
        id: d.id,
        summary: d.fields.summary,
        description: d.fields.description,
        status: d.fields.status,
        priority: d.fields.priority,
        assignee: d.fields.assignee,
        reporter: d.fields.reporter,
        created: d.fields.created,
        updated: d.fields.updated,
        fixVersions: d.fields.fixVersions,
        project: d.fields.project,
      };
    } else {
      details.issue = { error: `Failed to fetch issue: ${(issue.reason as Error).message}` };
    }

    if (members.status === "fulfilled") {
      details.testCases = members.value.data;
      details.testCaseCount = members.value.data.length;
    } else {
      details.testCases = [];
      details.testCaseCount = 0;
      details.testCasesError = (members.reason as Error).message;
    }

    if (cycles.status === "fulfilled") {
      details.testCycles = cycles.value.data;
      details.testCycleCount = cycles.value.data.length;
    } else {
      details.testCycles = [];
      details.testCycleCount = 0;
      details.testCyclesError = (cycles.reason as Error).message;
    }

    if (info.status === "fulfilled") {
      details.testPlanInformation = info.value.data;
    } else {
      details.testPlanInformation = null;
      details.testPlanInformationError = (info.reason as Error).message;
    }

    return details;
  }

  async getTestCasesInPlan(planId: string) {
    const response = await this.client.baseGet(
      this.synapsePath(`/public/testPlan/${planId}/members`)
    );
    return response.data;
  }

  async getTestCyclesInPlan(planId: string) {
    const response = await this.client.baseGet(
      this.synapsePath(`/public/testPlan/${planId}/cycles`)
    );
    return response.data;
  }

  async addTestCasesToPlan(planId: string, testCaseKeys: string[]) {
    const response = await this.client.basePost(
      this.synapsePath(`/public/testPlan/${planId}/addMembers`),
      { testCaseKeys }
    );
    return response.data;
  }

  async removeTestCasesFromPlan(planId: string, testCaseKeys: string[]) {
    const results = [];
    for (const key of testCaseKeys) {
      try {
        const response = await this.client.baseDelete(
          this.synapsePath(`/public/testPlan/${planId}/testCase/${key}`)
        );
        results.push({ testCaseKey: key, status: "success", response: response.data });
      } catch (error: any) {
        results.push({
          testCaseKey: key,
          status: "failed",
          error: error.message,
          details: error.response?.data || null,
        });
      }
    }
    return results;
  }

  // --- Test Cycles ---

  async createTestCycle(
    planId: string,
    cycleName: string,
    options?: {
      environment?: string;
      plannedStartDate?: string;
      plannedEndDate?: string;
      preloadRuns?: string;
    }
  ) {
    const payload: any = {
      name: cycleName,
      preloadRuns: options?.preloadRuns || "no",
    };
    if (options?.environment) payload.environment = options.environment;
    if (options?.plannedStartDate) payload.plannedStartDate = options.plannedStartDate;
    if (options?.plannedEndDate) payload.plannedEndDate = options.plannedEndDate;

    const response = await this.client.basePost(
      this.synapsePath(`/public/testPlan/${planId}/addCycle`),
      payload
    );
    return response.data;
  }

  async addTestCasesToCycle(planId: string, cycleName: string, testCaseKeys: string[]) {
    // Resolve cycle ID from name
    const cycles = await this.getTestCyclesInPlan(planId);
    const targetCycle = cycles.find(
      (c: any) => c.cycleName === cycleName || c.name === cycleName
    );

    if (!targetCycle) {
      throw new Error(
        `Test cycle '${cycleName}' not found. Available: ${cycles
          .map((c: any) => c.cycleName || c.name)
          .join(", ")}`
      );
    }

    const response = await this.client.basePost(
      this.synapsePath(`/public/testPlan/${planId}/addMembersToTestCycle`),
      {
        testCycleId: targetCycle.ID,
        testCycleName: cycleName,
        addTestCaseKeys: testCaseKeys,
      }
    );
    return response.data;
  }

  async getTestRunsInCycle(planId: string, cycleName: string) {
    const response = await this.client.baseGet(
      this.synapsePath(`/public/testPlan/${planId}/cycle/${cycleName}/testRuns`)
    );
    return response.data;
  }

  // --- Test Runs ---

  async getTestRunDetails(runId: string) {
    const response = await this.client.baseGet(
      this.synapsePath(`/public/${runId}`)
    );
    return response.data;
  }

  async getTestRunDetailsInPlan(planId: string) {
    const response = await this.client.baseGet(
      this.synapsePath(`/public/testPlan/${planId}/testPlanInformation`)
    );
    return response.data;
  }

  async updateTestRunStatus(
    runId: string,
    status: string,
    comment?: string,
    executedBy?: string
  ) {
    const payload: any = { status };
    if (comment) payload.comment = comment;
    if (executedBy) payload.executedBy = executedBy;

    const response = await this.client.basePut(
      this.synapsePath(`/public/testRun/${runId}/status`),
      payload
    );
    return response.data;
  }

  async updateTestRunResultInCycle(
    planId: string,
    cycleName: string,
    testCaseKey: string,
    result: string,
    comment?: string
  ) {
    const payload: any = { testcaseKey: testCaseKey, result };
    if (comment) payload.comment = comment;

    const response = await this.client.basePost(
      this.synapsePath(`/public/testPlan/${planId}/cycle/${cycleName}/updateTestRun`),
      payload
    );
    return response.data;
  }

  // --- Test Cases ---

  async getTestCaseSteps(testCaseKey: string) {
    const response = await this.client.baseGet(
      this.synapsePath(`/public/testCase/${testCaseKey}/steps`)
    );
    return response.data;
  }

  async addTestStep(
    testCaseKey: string,
    step: string,
    options?: {
      stepData?: string;
      expectedResult?: string;
      tcId?: string;
      sequenceNumber?: number;
    }
  ) {
    let tcId = options?.tcId;
    let sequenceNumber = options?.sequenceNumber;

    // Auto-resolve tcId and sequenceNumber if not provided
    if (!tcId || sequenceNumber === undefined) {
      const existingSteps = await this.getTestCaseSteps(testCaseKey);

      if (!existingSteps || existingSteps.length === 0) {
        // No existing steps - get issue ID directly
        if (!tcId) {
          const issue = await this.client.get(`/issue/${testCaseKey}`);
          tcId = issue.data.id.toString();
        }
        if (sequenceNumber === undefined) {
          sequenceNumber = 1;
        }
      } else {
        if (!tcId) {
          tcId = existingSteps[0].tcId.toString();
        }
        if (sequenceNumber === undefined) {
          const maxSeq = Math.max(...existingSteps.map((s: any) => parseInt(s.sequenceNumber)));
          sequenceNumber = maxSeq + 1;
        }
      }
    }

    const response = await this.client.basePost(
      this.synapsePath("/testStep/addTestStep"),
      {
        tcId: tcId!.toString(),
        step,
        stepData: options?.stepData || "",
        expectedResult: options?.expectedResult || "",
        sequenceNumber,
      }
    );

    return { tcId, sequenceNumber, response: response.data };
  }

  async updateTestStep(
    testCaseKey: string,
    stepId: string,
    updates: {
      step?: string;
      stepData?: string;
      expectedResult?: string;
      tcId?: string;
      sequenceNumber?: number;
    }
  ) {
    const existingSteps = await this.getTestCaseSteps(testCaseKey);

    if (!existingSteps || existingSteps.length === 0) {
      throw new Error(`No test steps found for ${testCaseKey}`);
    }

    const currentStep = existingSteps.find((s: any) => s.ID.toString() === stepId);
    if (!currentStep) {
      throw new Error(`Test step with ID ${stepId} not found in ${testCaseKey}`);
    }

    const tcId = updates.tcId || currentStep.tcId.toString();
    const sequenceNumber =
      updates.sequenceNumber !== undefined
        ? updates.sequenceNumber
        : parseInt(currentStep.sequenceNumber);

    const updatedStep = updates.step !== undefined ? updates.step : currentStep.step;
    const updatedStepData = updates.stepData !== undefined ? updates.stepData : currentStep.stepData;
    const updatedExpectedResult =
      updates.expectedResult !== undefined ? updates.expectedResult : currentStep.expectedResult;

    const changedFields: string[] = [];
    if (updates.step !== undefined) changedFields.push("step");
    if (updates.stepData !== undefined) changedFields.push("stepData");
    if (updates.expectedResult !== undefined) changedFields.push("expResult");

    const response = await this.client.basePut(
      this.synapsePath("/testStep/updateTestStep"),
      {
        ID: stepId,
        tcId: tcId.toString(),
        step: updatedStep,
        stepData: updatedStepData,
        expectedResult: updatedExpectedResult,
        sequenceNumber,
        changedFieldName: changedFields.join(","),
      }
    );

    return {
      stepId,
      tcId,
      sequenceNumber,
      changedFields,
      response: response.data,
    };
  }

  async deleteTestStep(
    testCaseKey: string,
    stepId: string,
    sequenceNumber?: number
  ) {
    if (sequenceNumber === undefined) {
      const existingSteps = await this.getTestCaseSteps(testCaseKey);

      if (!existingSteps || existingSteps.length === 0) {
        throw new Error(`No test steps found for ${testCaseKey}`);
      }

      const currentStep = existingSteps.find((s: any) => s.ID.toString() === stepId);
      if (!currentStep) {
        throw new Error(`Test step with ID ${stepId} not found in ${testCaseKey}`);
      }

      sequenceNumber = parseInt(currentStep.sequenceNumber);
    }

    const response = await this.client.baseDelete(
      this.synapsePath("/testStep/deleteTestStep"),
      { testStepId: stepId, sequenceNumber }
    );

    return { stepId, sequenceNumber, response: response.data };
  }

  async getLinkedTestCases(requirementKey: string) {
    const response = await this.client.baseGet(
      this.synapsePath(`/public/requirement/${requirementKey}/linkedTestCases`)
    );
    return response.data;
  }

  async createTestCase(
    project: string,
    summary: string,
    testSteps: Array<{ step: string; stepData?: string; expectedResult?: string }>,
    options?: {
      description?: string;
      priority?: string;
      region?: string;
      labels?: string[];
      requirementKey?: string;
    }
  ) {
    // Step 1: Create the test case issue
    const issueData: any = {
      fields: {
        project: { key: project },
        summary,
        issuetype: { name: "Test Case" },
      },
    };

    if (options?.region) {
      const regionField = resolveRegionField(project, options.region);
      if (regionField) {
        issueData.fields[regionField.fieldId] = [{ id: regionField.valueId }];
      }
    }

    if (options?.description) issueData.fields.description = options.description;
    if (options?.priority) issueData.fields.priority = { name: options.priority };
    if (options?.labels && options.labels.length > 0) issueData.fields.labels = options.labels;

    const createResponse = await this.client.post("/issue", issueData);
    const testCaseKey = createResponse.data.key;
    const testCaseId = createResponse.data.id;

    // Step 2: Link to requirement if provided
    let linkResult = null;
    if (options?.requirementKey) {
      try {
        await this.client.basePost(
          this.synapsePath(`/public/testCase/${testCaseKey}/requirement/${options.requirementKey}`),
          {}
        );
        linkResult = "success";
      } catch (error: any) {
        linkResult = `failed: ${error.message}`;
      }
    }

    // Step 3: Add test steps
    const addedSteps = [];
    for (let i = 0; i < testSteps.length; i++) {
      const ts = testSteps[i];
      try {
        const stepResponse = await this.client.basePost(
          this.synapsePath("/testStep/addTestStep"),
          {
            tcId: testCaseId.toString(),
            step: ts.step,
            stepData: ts.stepData || "",
            expectedResult: ts.expectedResult || "",
            sequenceNumber: i + 1,
          }
        );
        addedSteps.push({
          sequenceNumber: i + 1,
          step: ts.step,
          status: "success",
          response: stepResponse.data,
        });
      } catch (error: any) {
        addedSteps.push({
          sequenceNumber: i + 1,
          step: ts.step,
          status: "failed",
          error: error.message,
        });
      }
    }

    return {
      testCaseKey,
      testCaseId,
      linkedToRequirement: linkResult || "N/A",
      totalSteps: testSteps.length,
      addedSteps,
    };
  }
}

// ============================================================================
// Section 5: JiraOperations Class
// ============================================================================

class JiraOperations {
  private client: JiraClient;
  private converter: MarkdownToAdfConverter;
  private config: JiraConfig;

  constructor(client: JiraClient, converter: MarkdownToAdfConverter, config: JiraConfig) {
    this.client = client;
    this.converter = converter;
    this.config = config;
  }

  // --- Issues ---

  async searchIssues(jql: string, fields?: string[], maxResults: number = 50) {
    const searchEndpoint = this.config.apiVersion === "3" ? "/search/jql" : "/search";
    const response = await this.client.get(searchEndpoint, {
      jql,
      maxResults,
      fields: fields?.join(","),
    });
    return response.data;
  }

  async getIssue(issueKey: string) {
    const response = await this.client.get(`/issue/${issueKey}`);
    return response.data;
  }

  async createIssue(
    project: string,
    summary: string,
    issueType: string,
    options?: {
      description?: string;
      markdown?: string;
      priority?: string;
      assignee?: string;
      region?: string;
      customFields?: Record<string, any>;
    }
  ) {
    const issueData: any = {
      fields: {
        project: { key: project },
        summary,
        issuetype: { name: issueType },
      },
    };

    // Handle description - markdown takes precedence
    if (options?.markdown) {
      if (this.config.apiVersion === "3") {
        issueData.fields.description = this.converter.convert(options.markdown);
      } else {
        // v2 API doesn't support ADF, use plain text
        issueData.fields.description = options.markdown;
      }
    } else if (options?.description) {
      issueData.fields.description = options.description;
    }

    if (options?.priority) issueData.fields.priority = { name: options.priority };
    if (options?.assignee) issueData.fields.assignee = { name: options.assignee };

    // Region handling
    if (options?.region) {
      const regionField = resolveRegionField(project, options.region);
      if (regionField) {
        issueData.fields[regionField.fieldId] = [{ id: regionField.valueId }];
      }
    }

    // Custom fields
    if (options?.customFields) {
      for (const [key, value] of Object.entries(options.customFields)) {
        issueData.fields[key] = value;
      }
    }

    const response = await this.client.post("/issue", issueData);
    return response.data;
  }

  async updateIssue(issueKey: string, fields: Record<string, any>) {
    await this.client.put(`/issue/${issueKey}`, { fields });
    return { success: true, issueKey };
  }

  async updateDescription(issueKey: string, markdown: string) {
    let description: any;
    if (this.config.apiVersion === "3") {
      description = this.converter.convert(markdown);
    } else {
      description = markdown;
    }
    await this.client.put(`/issue/${issueKey}`, {
      fields: { description },
    });
    return { success: true, issueKey };
  }

  async addComment(issueKey: string, comment: string, useMarkdown: boolean = false) {
    let body: any;
    if (useMarkdown && this.config.apiVersion === "3") {
      body = this.converter.convert(comment);
    } else {
      body = comment;
    }
    const response = await this.client.post(`/issue/${issueKey}/comment`, { body });
    return response.data;
  }

  async transitionIssue(issueKey: string, transitionName: string) {
    const transitionsResponse = await this.client.get(`/issue/${issueKey}/transitions`);
    const transitions = transitionsResponse.data.transitions;

    const transition = transitions.find(
      (t: any) => t.name.toLowerCase() === transitionName.toLowerCase()
    );

    if (!transition) {
      throw new Error(
        `Transition '${transitionName}' not found. Available: ${transitions
          .map((t: any) => t.name)
          .join(", ")}`
      );
    }

    await this.client.post(`/issue/${issueKey}/transitions`, {
      transition: { id: transition.id },
    });

    return { success: true, issueKey, transitionName: transition.name };
  }

  async getTransitions(issueKey: string) {
    const response = await this.client.get(`/issue/${issueKey}/transitions`);
    return response.data.transitions;
  }

  async deleteIssue(issueKey: string, deleteSubtasks: boolean = false) {
    await this.client.delete(`/issue/${issueKey}`, {
      deleteSubtasks: deleteSubtasks.toString(),
    });
    return { success: true, issueKey, deleted: true };
  }

  // --- Attachments ---

  async uploadAttachment(issueKey: string, filePath: string) {
    if (!fs.existsSync(filePath)) {
      throw new Error(`File not found: ${filePath}`);
    }

    const formData = new FormData();
    formData.append("file", fs.createReadStream(filePath), path.basename(filePath));

    const response = await this.client.upload(`/issue/${issueKey}/attachments`, formData);
    return response.data;
  }

  async uploadMultipleAttachments(issueKey: string, filePaths: string[]) {
    const results = [];
    for (const filePath of filePaths) {
      try {
        const data = await this.uploadAttachment(issueKey, filePath);
        results.push({ filePath, status: "success", data });
      } catch (error: any) {
        results.push({ filePath, status: "failed", error: error.message });
      }
    }
    return results;
  }

  async downloadAttachments(issueKey: string, outputDir: string) {
    const issue = await this.getIssue(issueKey);
    const attachments = issue.fields.attachment;

    if (!attachments || attachments.length === 0) {
      return { issueKey, attachmentCount: 0, downloadResults: [] };
    }

    if (!fs.existsSync(outputDir)) {
      fs.mkdirSync(outputDir, { recursive: true });
    }

    const downloadResults = [];
    for (const attachment of attachments) {
      const outputPath = path.join(outputDir, attachment.filename);
      try {
        const buffer = await this.client.download(attachment.content);
        fs.writeFileSync(outputPath, buffer);
        downloadResults.push({
          filename: attachment.filename,
          size: attachment.size,
          mimeType: attachment.mimeType,
          outputPath,
          status: "success",
        });
      } catch (error: any) {
        downloadResults.push({
          filename: attachment.filename,
          size: attachment.size,
          mimeType: attachment.mimeType,
          outputPath,
          status: "failed",
          error: error.message,
        });
      }
    }

    return {
      issueKey,
      outputDir,
      totalAttachments: attachments.length,
      successCount: downloadResults.filter((r) => r.status === "success").length,
      failedCount: downloadResults.filter((r) => r.status === "failed").length,
      downloadResults,
    };
  }

  // --- Linking ---

  async linkIssues(inwardKey: string, outwardKey: string, linkType: string) {
    await this.client.post("/issueLink", {
      type: { name: linkType },
      inwardIssue: { key: inwardKey },
      outwardIssue: { key: outwardKey },
    });
    return { success: true, inwardKey, outwardKey, linkType };
  }

  async getIssueLinks(issueKey: string) {
    const issue = await this.getIssue(issueKey);
    return issue.fields.issuelinks || [];
  }

  // --- Watchers ---

  async addWatcher(issueKey: string, accountId: string) {
    await this.client.post(`/issue/${issueKey}/watchers`, JSON.stringify(accountId));
    return { success: true, issueKey, accountId };
  }

  async getWatchers(issueKey: string) {
    const response = await this.client.get(`/issue/${issueKey}/watchers`);
    return response.data;
  }

  // --- Projects & Meta ---

  async getProjects() {
    const response = await this.client.get("/project");
    return response.data;
  }

  async getCreateMeta(project: string, issueType: string) {
    const response = await this.client.get("/issue/createmeta", {
      projectKeys: project,
      issuetypeNames: issueType,
      expand: "projects.issuetypes.fields",
    });

    const projectData = response.data.projects[0];
    if (!projectData) {
      throw new Error(`Project ${project} not found or no access`);
    }

    const issueTypeData = projectData.issuetypes[0];
    if (!issueTypeData) {
      throw new Error(
        `Issue type '${issueType}' not found in ${project}. Available: ${projectData.issuetypes
          .map((it: any) => it.name)
          .join(", ")}`
      );
    }

    const mandatoryFields: any[] = [];
    const optionalFields: any[] = [];

    for (const [fieldKey, fieldData] of Object.entries(issueTypeData.fields)) {
      const field: any = fieldData;
      const fieldInfo = {
        key: fieldKey,
        name: field.name,
        required: field.required || false,
        schema: field.schema,
        hasDefaultValue: field.hasDefaultValue || false,
        allowedValues: field.allowedValues || null,
        autoCompleteUrl: field.autoCompleteUrl || null,
      };

      if (field.required) {
        mandatoryFields.push(fieldInfo);
      } else {
        optionalFields.push(fieldInfo);
      }
    }

    return {
      project: projectData.key,
      issueType: issueTypeData.name,
      mandatoryFields,
      optionalFields,
      totalMandatory: mandatoryFields.length,
      totalOptional: optionalFields.length,
    };
  }

  // --- Boards & Sprints (Agile API) ---

  async getBoards(projectKeyOrId?: string) {
    const params: Record<string, any> = {};
    if (projectKeyOrId) params.projectKeyOrId = projectKeyOrId;

    const response = await this.client.baseGet("/rest/agile/1.0/board", params);
    return response.data;
  }

  async getSprints(boardId: string, state?: string) {
    const params: Record<string, any> = {};
    if (state) params.state = state;

    const response = await this.client.baseGet(
      `/rest/agile/1.0/board/${boardId}/sprint`,
      params
    );
    return response.data;
  }

  async moveIssuesToSprint(sprintId: string, issueKeys: string[]) {
    const response = await this.client.basePost(
      `/rest/agile/1.0/sprint/${sprintId}/issue`,
      { issues: issueKeys }
    );
    return response.data;
  }
}

// ============================================================================
// Section 6: MCP Tool Definitions
// ============================================================================

const tools: Tool[] = [
  // --- Group 1: Issue Management ---
  {
    name: "search_issues",
    description:
      "Search for Jira issues using JQL (Jira Query Language). Returns issue details including key, summary, status, assignee, and more.",
    inputSchema: {
      type: "object",
      properties: {
        jql: {
          type: "string",
          description: "JQL query string (e.g., 'project = PROJ AND status = Open')",
        },
        maxResults: {
          type: "number",
          description: "Maximum number of results to return (default: 50)",
          default: 50,
        },
        fields: {
          type: "array",
          items: { type: "string" },
          description: "Specific fields to return (default: all)",
        },
      },
      required: ["jql"],
    },
  },
  {
    name: "get_issue",
    description: "Get detailed information about a specific Jira issue by its key (e.g., PROJ-123)",
    inputSchema: {
      type: "object",
      properties: {
        issueKey: {
          type: "string",
          description: "The issue key (e.g., PROJ-123)",
        },
      },
      required: ["issueKey"],
    },
  },
  {
    name: "create_issue",
    description:
      "Create a new Jira issue. Supports markdown descriptions (converted to ADF for API v3). For projects with mandatory custom fields, use get_create_meta first. The region parameter is resolved via JIRA_REGION_MAP config.",
    inputSchema: {
      type: "object",
      properties: {
        project: {
          type: "string",
          description: "Project key (e.g., PROJ, WVENH)",
        },
        summary: {
          type: "string",
          description: "Issue summary/title",
        },
        issueType: {
          type: "string",
          description: "Issue type (e.g., Bug, Task, Story, Epic)",
          default: "Task",
        },
        description: {
          type: "string",
          description: "Issue description (plain text)",
        },
        markdown: {
          type: "string",
          description:
            "Issue description in Markdown format. Converted to ADF for rich formatting (headings, bold, tables, code blocks, links). Takes precedence over description.",
        },
        priority: {
          type: "string",
          description: "Priority (e.g., High, Medium, Low)",
        },
        assignee: {
          type: "string",
          description: "Assignee username or account ID",
        },
        region: {
          type: "string",
          description:
            "Region (e.g., EMEA, LATAM, APAC, KOREA, GLOBAL). Resolved via JIRA_REGION_MAP env var.",
        },
        customFields: {
          type: "object",
          description:
            'Custom fields as key-value pairs (e.g., {"customfield_10001": "value"}). Use get_create_meta to discover fields.',
        },
      },
      required: ["project", "summary", "issueType"],
    },
  },
  {
    name: "update_issue",
    description: "Update fields on an existing Jira issue",
    inputSchema: {
      type: "object",
      properties: {
        issueKey: {
          type: "string",
          description: "The issue key (e.g., PROJ-123)",
        },
        fields: {
          type: "object",
          description:
            "Fields to update (e.g., {summary: 'New title', description: 'New description'})",
        },
      },
      required: ["issueKey", "fields"],
    },
  },
  {
    name: "update_description",
    description:
      "Update an issue's description from Markdown. Converts to rich ADF format with headings, bold, tables, code blocks, links, and more.",
    inputSchema: {
      type: "object",
      properties: {
        issueKey: {
          type: "string",
          description: "The issue key (e.g., PROJ-123)",
        },
        markdown: {
          type: "string",
          description: "The new description in Markdown format",
        },
      },
      required: ["issueKey", "markdown"],
    },
  },
  {
    name: "add_comment",
    description:
      "Add a comment to a Jira issue. Supports optional Markdown formatting via useMarkdown flag.",
    inputSchema: {
      type: "object",
      properties: {
        issueKey: {
          type: "string",
          description: "The issue key (e.g., PROJ-123)",
        },
        comment: {
          type: "string",
          description: "Comment text to add",
        },
        useMarkdown: {
          type: "boolean",
          description:
            "If true, converts the comment from Markdown to ADF for rich formatting (default: false)",
          default: false,
        },
      },
      required: ["issueKey", "comment"],
    },
  },
  {
    name: "transition_issue",
    description:
      "Transition an issue to a different status (e.g., from 'To Do' to 'In Progress')",
    inputSchema: {
      type: "object",
      properties: {
        issueKey: {
          type: "string",
          description: "The issue key (e.g., PROJ-123)",
        },
        transitionName: {
          type: "string",
          description: "Name of the transition (e.g., 'Start Progress', 'Done')",
        },
      },
      required: ["issueKey", "transitionName"],
    },
  },
  {
    name: "get_transitions",
    description: "List available transitions for a Jira issue",
    inputSchema: {
      type: "object",
      properties: {
        issueKey: {
          type: "string",
          description: "The issue key (e.g., PROJ-123)",
        },
      },
      required: ["issueKey"],
    },
  },
  {
    name: "upload_attachment",
    description: "Upload a file as an attachment to a Jira issue",
    inputSchema: {
      type: "object",
      properties: {
        issueKey: {
          type: "string",
          description: "The issue key (e.g., PROJ-123)",
        },
        filePath: {
          type: "string",
          description: "Absolute path to the file to upload",
        },
      },
      required: ["issueKey", "filePath"],
    },
  },
  {
    name: "upload_multiple_attachments",
    description: "Upload multiple files as attachments to a Jira issue",
    inputSchema: {
      type: "object",
      properties: {
        issueKey: {
          type: "string",
          description: "The issue key (e.g., PROJ-123)",
        },
        filePaths: {
          type: "array",
          items: { type: "string" },
          description: "Array of absolute paths to files to upload",
        },
      },
      required: ["issueKey", "filePaths"],
    },
  },
  {
    name: "download_attachments",
    description:
      "Download all attachments from a Jira issue and save them to a local directory.",
    inputSchema: {
      type: "object",
      properties: {
        issueKey: {
          type: "string",
          description: "The issue key (e.g., PROJ-123)",
        },
        outputDir: {
          type: "string",
          description:
            "Local directory path where attachments should be saved. Directory will be created if it doesn't exist.",
        },
      },
      required: ["issueKey", "outputDir"],
    },
  },
  {
    name: "link_issues",
    description:
      "Create a link between two Jira issues (e.g., 'Relates to', 'Blocks', 'is blocked by')",
    inputSchema: {
      type: "object",
      properties: {
        inwardIssueKey: {
          type: "string",
          description: "The inward issue key (e.g., PROJ-123)",
        },
        outwardIssueKey: {
          type: "string",
          description: "The outward issue key (e.g., PROJ-456)",
        },
        linkType: {
          type: "string",
          description:
            "The link type name (e.g., 'Relates', 'Blocks', 'Duplicate', 'Cloners')",
        },
      },
      required: ["inwardIssueKey", "outwardIssueKey", "linkType"],
    },
  },
  {
    name: "get_issue_links",
    description: "Get all links for a Jira issue",
    inputSchema: {
      type: "object",
      properties: {
        issueKey: {
          type: "string",
          description: "The issue key (e.g., PROJ-123)",
        },
      },
      required: ["issueKey"],
    },
  },
  {
    name: "delete_issue",
    description: "Delete a Jira issue. Use with caution.",
    inputSchema: {
      type: "object",
      properties: {
        issueKey: {
          type: "string",
          description: "The issue key (e.g., PROJ-123)",
        },
        deleteSubtasks: {
          type: "boolean",
          description: "Also delete subtasks (default: false)",
          default: false,
        },
      },
      required: ["issueKey"],
    },
  },

  // --- Group 2: Project & Meta ---
  {
    name: "get_projects",
    description: "List all available Jira projects",
    inputSchema: {
      type: "object",
      properties: {},
    },
  },
  {
    name: "get_create_meta",
    description:
      "Get metadata for creating issues in a project, including mandatory and optional custom fields for a specific issue type.",
    inputSchema: {
      type: "object",
      properties: {
        project: {
          type: "string",
          description: "Project key (e.g., WVENH, PROJ)",
        },
        issueType: {
          type: "string",
          description: "Issue type name (e.g., Story, Task, Bug, Epic)",
        },
      },
      required: ["project", "issueType"],
    },
  },

  // --- Group 3: Watchers ---
  {
    name: "add_watcher",
    description: "Add a watcher to a Jira issue",
    inputSchema: {
      type: "object",
      properties: {
        issueKey: {
          type: "string",
          description: "The issue key (e.g., PROJ-123)",
        },
        accountId: {
          type: "string",
          description: "The account ID or username of the watcher to add",
        },
      },
      required: ["issueKey", "accountId"],
    },
  },
  {
    name: "get_watchers",
    description: "Get all watchers for a Jira issue",
    inputSchema: {
      type: "object",
      properties: {
        issueKey: {
          type: "string",
          description: "The issue key (e.g., PROJ-123)",
        },
      },
      required: ["issueKey"],
    },
  },

  // --- Group 4: Agile/Sprint ---
  {
    name: "get_boards",
    description: "List Jira boards, optionally filtered by project",
    inputSchema: {
      type: "object",
      properties: {
        projectKeyOrId: {
          type: "string",
          description: "Optional project key or ID to filter boards",
        },
      },
    },
  },
  {
    name: "get_sprints",
    description: "List sprints for a board",
    inputSchema: {
      type: "object",
      properties: {
        boardId: {
          type: "string",
          description: "The board ID",
        },
        state: {
          type: "string",
          description:
            "Optional state filter: 'active', 'closed', or 'future'",
        },
      },
      required: ["boardId"],
    },
  },
  {
    name: "move_issues_to_sprint",
    description: "Move one or more issues to a sprint",
    inputSchema: {
      type: "object",
      properties: {
        sprintId: {
          type: "string",
          description: "The sprint ID",
        },
        issueKeys: {
          type: "array",
          items: { type: "string" },
          description: "Array of issue keys to move (e.g., ['PROJ-1', 'PROJ-2'])",
        },
      },
      required: ["sprintId", "issueKeys"],
    },
  },

  // --- Group 5: Synapse Test Management ---
  {
    name: "get_test_plan_details",
    description:
      "Get detailed information about a test plan including its properties, cycles, and statistics using Synapse API.",
    inputSchema: {
      type: "object",
      properties: {
        testPlanId: {
          type: "string",
          description: "The test plan Jira issue key or ID (e.g., 'PROJ-123' or '12345')",
        },
      },
      required: ["testPlanId"],
    },
  },
  {
    name: "get_test_cases_in_test_plan",
    description: "Returns all the test cases in a specific test plan",
    inputSchema: {
      type: "object",
      properties: {
        testPlanId: {
          type: "string",
          description: "The test plan Jira issue key or ID",
        },
      },
      required: ["testPlanId"],
    },
  },
  {
    name: "get_test_cycles_in_test_plan",
    description: "Returns all test cycles in a specific test plan using Synapse API",
    inputSchema: {
      type: "object",
      properties: {
        testPlanId: {
          type: "string",
          description: "The test plan Jira issue key or ID",
        },
      },
      required: ["testPlanId"],
    },
  },
  {
    name: "get_test_run_details",
    description: "Returns the details of a specific test run using Synapse API",
    inputSchema: {
      type: "object",
      properties: {
        testRunId: {
          type: "string",
          description: "The ID of the test run to get details for",
        },
      },
      required: ["testRunId"],
    },
  },
  {
    name: "get_test_run_details_in_test_plan",
    description: "Returns the test run details from a Test Plan using Synapse API",
    inputSchema: {
      type: "object",
      properties: {
        testPlanId: {
          type: "string",
          description: "The test plan Jira issue key or ID",
        },
      },
      required: ["testPlanId"],
    },
  },
  {
    name: "get_test_runs_in_test_cycle",
    description: "Returns test runs in a specified test cycle using Synapse API",
    inputSchema: {
      type: "object",
      properties: {
        testPlanId: {
          type: "string",
          description: "The test plan Jira issue key or ID",
        },
        testCycleName: {
          type: "string",
          description: "The name of the test cycle",
        },
      },
      required: ["testPlanId", "testCycleName"],
    },
  },
  {
    name: "get_test_case_steps",
    description: "Returns the test steps for a specific test case using Synapse API",
    inputSchema: {
      type: "object",
      properties: {
        testCaseKey: {
          type: "string",
          description: "The Jira issue key of the test case (e.g., PROJ-123)",
        },
      },
      required: ["testCaseKey"],
    },
  },
  {
    name: "add_test_step",
    description:
      "Add a new test step to a test case using Synapse API. Auto-resolves tcId and sequenceNumber if not provided.",
    inputSchema: {
      type: "object",
      properties: {
        testCaseKey: {
          type: "string",
          description: "The Jira issue key of the test case (e.g., PROJ-123)",
        },
        step: {
          type: "string",
          description: "The test step description",
        },
        stepData: {
          type: "string",
          description: "Additional test step data (optional)",
        },
        expectedResult: {
          type: "string",
          description: "Expected result for this test step (optional)",
        },
        tcId: {
          type: "string",
          description: "Test case ID (optional, auto-fetched if not provided)",
        },
        sequenceNumber: {
          type: "number",
          description: "Sequence number (optional, auto-calculated if not provided)",
        },
      },
      required: ["testCaseKey", "step"],
    },
  },
  {
    name: "update_test_step",
    description:
      "Update an existing test step in a test case using Synapse API. Auto-resolves tcId and sequenceNumber.",
    inputSchema: {
      type: "object",
      properties: {
        testCaseKey: {
          type: "string",
          description: "The Jira issue key of the test case (e.g., PROJ-123)",
        },
        stepId: {
          type: "string",
          description: "The ID of the test step to update",
        },
        step: {
          type: "string",
          description: "Updated test step description (optional)",
        },
        stepData: {
          type: "string",
          description: "Updated test step data (optional)",
        },
        expectedResult: {
          type: "string",
          description: "Updated expected result (optional)",
        },
        tcId: {
          type: "string",
          description: "Test case ID (optional, auto-fetched if not provided)",
        },
        sequenceNumber: {
          type: "number",
          description: "Sequence number (optional, auto-fetched if not provided)",
        },
      },
      required: ["testCaseKey", "stepId"],
    },
  },
  {
    name: "delete_test_step",
    description: "Delete a test step from a test case using Synapse API",
    inputSchema: {
      type: "object",
      properties: {
        testCaseKey: {
          type: "string",
          description: "The Jira issue key of the test case (e.g., PROJ-123)",
        },
        stepId: {
          type: "string",
          description: "The ID of the test step to delete",
        },
        sequenceNumber: {
          type: "number",
          description: "Sequence number (optional, auto-fetched if not provided)",
        },
      },
      required: ["testCaseKey", "stepId"],
    },
  },
  {
    name: "get_linked_test_cases",
    description: "Returns all test cases linked to a requirement/story using Synapse API",
    inputSchema: {
      type: "object",
      properties: {
        requirementKey: {
          type: "string",
          description: "The Jira issue key of the requirement/story (e.g., PROJ-123)",
        },
      },
      required: ["requirementKey"],
    },
  },
  {
    name: "create_test_case",
    description:
      "Create a new test case with test steps using Synapse API. Creates the issue and adds all provided test steps.",
    inputSchema: {
      type: "object",
      properties: {
        project: {
          type: "string",
          description: "Project key (e.g., PROJ)",
        },
        summary: {
          type: "string",
          description: "Test case summary/title",
        },
        description: {
          type: "string",
          description: "Test case description (optional)",
        },
        priority: {
          type: "string",
          description: "Priority (e.g., High, Medium, Low) (optional)",
        },
        region: {
          type: "string",
          description:
            "Region (e.g., EMEA, LATAM, APAC, KOREA, GLOBAL). Resolved via JIRA_REGION_MAP.",
        },
        labels: {
          type: "array",
          items: { type: "string" },
          description: "Array of labels to add (optional)",
        },
        requirementKey: {
          type: "string",
          description: "Requirement/story key to link to (e.g., PROJ-123) (optional)",
        },
        testSteps: {
          type: "array",
          items: {
            type: "object",
            properties: {
              step: { type: "string", description: "The test step description" },
              stepData: { type: "string", description: "Additional test step data (optional)" },
              expectedResult: {
                type: "string",
                description: "Expected result (optional)",
              },
            },
            required: ["step"],
          },
          description: "Array of test steps to add",
        },
      },
      required: ["project", "summary", "testSteps"],
    },
  },
  {
    name: "add_test_cases_to_test_plan",
    description: "Add one or multiple test cases to a test plan using Synapse API",
    inputSchema: {
      type: "object",
      properties: {
        testPlanId: {
          type: "string",
          description: "The test plan Jira issue key or ID",
        },
        testCaseKeys: {
          type: "array",
          items: { type: "string" },
          description: "Array of test case keys to add (e.g., ['PROJ-123', 'PROJ-124'])",
        },
      },
      required: ["testPlanId", "testCaseKeys"],
    },
  },
  {
    name: "remove_test_cases_from_test_plan",
    description: "Remove one or multiple test cases from a test plan using Synapse API",
    inputSchema: {
      type: "object",
      properties: {
        testPlanId: {
          type: "string",
          description: "The test plan Jira issue key or ID",
        },
        testCaseKeys: {
          type: "array",
          items: { type: "string" },
          description: "Array of test case keys to remove",
        },
      },
      required: ["testPlanId", "testCaseKeys"],
    },
  },
  {
    name: "update_test_run_status",
    description:
      "Update the execution status of a test run using Synapse API (e.g., Pass, Fail, Blocked)",
    inputSchema: {
      type: "object",
      properties: {
        testRunId: {
          type: "string",
          description: "The ID of the test run to update",
        },
        status: {
          type: "string",
          description: "Execution status (e.g., Pass, Fail, Blocked, Not Executed, In Progress)",
        },
        comment: {
          type: "string",
          description: "Optional comment about the test execution",
        },
        executedBy: {
          type: "string",
          description: "Optional username of the person who executed the test",
        },
      },
      required: ["testRunId", "status"],
    },
  },
  {
    name: "update_test_run_result_in_cycle",
    description:
      "Update test run result in a specific test cycle. Simpler alternative to update_test_run_status (no run ID needed).",
    inputSchema: {
      type: "object",
      properties: {
        testPlanId: {
          type: "string",
          description: "The test plan Jira issue key or ID",
        },
        testCycleName: {
          type: "string",
          description: "Name of the test cycle (e.g., 'Sprint 1')",
        },
        testCaseKey: {
          type: "string",
          description: "The test case key (e.g., 'PROJ-123')",
        },
        result: {
          type: "string",
          description: "Test execution result (e.g., 'Pass', 'Fail', 'Blocked')",
        },
        comment: {
          type: "string",
          description: "Optional comment about the test execution",
        },
      },
      required: ["testPlanId", "testCycleName", "testCaseKey", "result"],
    },
  },
  {
    name: "create_test_cycle",
    description: "Create a new test cycle (iteration) in a test plan using Synapse API",
    inputSchema: {
      type: "object",
      properties: {
        testPlanId: {
          type: "string",
          description: "The test plan Jira issue key or ID",
        },
        cycleName: {
          type: "string",
          description: "Name of the test cycle (e.g., 'Sprint 1', 'Release 1.0')",
        },
        environment: {
          type: "string",
          description: "Optional environment name (e.g., 'SIT', 'UAT', 'PROD')",
        },
        plannedStartDate: {
          type: "string",
          description: "Optional planned start date (YYYY-MM-DD)",
        },
        plannedEndDate: {
          type: "string",
          description: "Optional planned end date (YYYY-MM-DD)",
        },
        preloadRuns: {
          type: "string",
          description: "Optional: 'yes' or 'no' (default: 'no')",
        },
      },
      required: ["testPlanId", "cycleName"],
    },
  },
  {
    name: "add_test_cases_to_test_cycle",
    description:
      "Add test cases to a specific test cycle within a test plan. Cycle ID is auto-resolved from name.",
    inputSchema: {
      type: "object",
      properties: {
        testPlanId: {
          type: "string",
          description: "The test plan Jira issue key or ID",
        },
        testCycleName: {
          type: "string",
          description: "Name of the test cycle to add test cases to",
        },
        testCaseKeys: {
          type: "array",
          items: { type: "string" },
          description: "Array of test case keys to add to the test cycle",
        },
      },
      required: ["testPlanId", "testCycleName", "testCaseKeys"],
    },
  },
];

// ============================================================================
// Section 7: MCP Server Setup & Request Routing
// ============================================================================

const jiraClient = new JiraClient(config);
const mdConverter = new MarkdownToAdfConverter();
const jiraOps = new JiraOperations(jiraClient, mdConverter, config);
const synapseClient = new SynapseClient(jiraClient, config.baseUrl);

const server = new Server(
  { name: "jira-mcp-server", version: "1.0.0" },
  { capabilities: { tools: {} } }
);

server.setRequestHandler(ListToolsRequestSchema, async () => {
  return { tools };
});

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  try {
    switch (name) {
      // --- Issue Management ---
      case "search_issues": {
        const { jql, maxResults, fields } = args as {
          jql: string;
          maxResults?: number;
          fields?: string[];
        };
        const data = await jiraOps.searchIssues(jql, fields, maxResults);
        return formatSuccess(data);
      }

      case "get_issue": {
        const { issueKey } = args as { issueKey: string };
        const data = await jiraOps.getIssue(issueKey);
        return formatSuccess(data);
      }

      case "create_issue": {
        const { project, summary, issueType, description, markdown, priority, assignee, region, customFields } =
          args as {
            project: string;
            summary: string;
            issueType: string;
            description?: string;
            markdown?: string;
            priority?: string;
            assignee?: string;
            region?: string;
            customFields?: Record<string, any>;
          };
        const data = await jiraOps.createIssue(project, summary, issueType, {
          description,
          markdown,
          priority,
          assignee,
          region,
          customFields,
        });
        return formatSuccess(data);
      }

      case "update_issue": {
        const { issueKey, fields } = args as { issueKey: string; fields: Record<string, any> };
        const data = await jiraOps.updateIssue(issueKey, fields);
        return formatSuccess(data);
      }

      case "update_description": {
        const { issueKey, markdown } = args as { issueKey: string; markdown: string };
        const data = await jiraOps.updateDescription(issueKey, markdown);
        return formatSuccess(data);
      }

      case "add_comment": {
        const { issueKey, comment, useMarkdown } = args as {
          issueKey: string;
          comment: string;
          useMarkdown?: boolean;
        };
        const data = await jiraOps.addComment(issueKey, comment, useMarkdown);
        return formatSuccess(data);
      }

      case "transition_issue": {
        const { issueKey, transitionName } = args as {
          issueKey: string;
          transitionName: string;
        };
        const data = await jiraOps.transitionIssue(issueKey, transitionName);
        return formatSuccess(data);
      }

      case "get_transitions": {
        const { issueKey } = args as { issueKey: string };
        const data = await jiraOps.getTransitions(issueKey);
        return formatSuccess(data);
      }

      case "upload_attachment": {
        const { issueKey, filePath } = args as { issueKey: string; filePath: string };
        const data = await jiraOps.uploadAttachment(issueKey, filePath);
        return formatSuccess(data);
      }

      case "upload_multiple_attachments": {
        const { issueKey, filePaths } = args as { issueKey: string; filePaths: string[] };
        const data = await jiraOps.uploadMultipleAttachments(issueKey, filePaths);
        return formatSuccess(data);
      }

      case "download_attachments": {
        const { issueKey, outputDir } = args as { issueKey: string; outputDir: string };
        const data = await jiraOps.downloadAttachments(issueKey, outputDir);
        return formatSuccess(data);
      }

      case "link_issues": {
        const { inwardIssueKey, outwardIssueKey, linkType } = args as {
          inwardIssueKey: string;
          outwardIssueKey: string;
          linkType: string;
        };
        const data = await jiraOps.linkIssues(inwardIssueKey, outwardIssueKey, linkType);
        return formatSuccess(data);
      }

      case "get_issue_links": {
        const { issueKey } = args as { issueKey: string };
        const data = await jiraOps.getIssueLinks(issueKey);
        return formatSuccess(data);
      }

      case "delete_issue": {
        const { issueKey, deleteSubtasks } = args as {
          issueKey: string;
          deleteSubtasks?: boolean;
        };
        const data = await jiraOps.deleteIssue(issueKey, deleteSubtasks);
        return formatSuccess(data);
      }

      // --- Project & Meta ---
      case "get_projects": {
        const data = await jiraOps.getProjects();
        return formatSuccess(data);
      }

      case "get_create_meta": {
        const { project, issueType } = args as { project: string; issueType: string };
        const data = await jiraOps.getCreateMeta(project, issueType);
        return formatSuccess(data);
      }

      // --- Watchers ---
      case "add_watcher": {
        const { issueKey, accountId } = args as { issueKey: string; accountId: string };
        const data = await jiraOps.addWatcher(issueKey, accountId);
        return formatSuccess(data);
      }

      case "get_watchers": {
        const { issueKey } = args as { issueKey: string };
        const data = await jiraOps.getWatchers(issueKey);
        return formatSuccess(data);
      }

      // --- Agile/Sprint ---
      case "get_boards": {
        const { projectKeyOrId } = args as { projectKeyOrId?: string };
        const data = await jiraOps.getBoards(projectKeyOrId);
        return formatSuccess(data);
      }

      case "get_sprints": {
        const { boardId, state } = args as { boardId: string; state?: string };
        const data = await jiraOps.getSprints(boardId, state);
        return formatSuccess(data);
      }

      case "move_issues_to_sprint": {
        const { sprintId, issueKeys } = args as { sprintId: string; issueKeys: string[] };
        const data = await jiraOps.moveIssuesToSprint(sprintId, issueKeys);
        return formatSuccess(data);
      }

      // --- Synapse Test Management ---
      case "get_test_plan_details": {
        const { testPlanId } = args as { testPlanId: string };
        const data = await synapseClient.getTestPlanDetails(testPlanId);
        return formatSuccess(data);
      }

      case "get_test_cases_in_test_plan": {
        const { testPlanId } = args as { testPlanId: string };
        const data = await synapseClient.getTestCasesInPlan(testPlanId);
        return formatSuccess(data);
      }

      case "get_test_cycles_in_test_plan": {
        const { testPlanId } = args as { testPlanId: string };
        const data = await synapseClient.getTestCyclesInPlan(testPlanId);
        return formatSuccess(data);
      }

      case "get_test_run_details": {
        const { testRunId } = args as { testRunId: string };
        const data = await synapseClient.getTestRunDetails(testRunId);
        return formatSuccess(data);
      }

      case "get_test_run_details_in_test_plan": {
        const { testPlanId } = args as { testPlanId: string };
        const data = await synapseClient.getTestRunDetailsInPlan(testPlanId);
        return formatSuccess(data);
      }

      case "get_test_runs_in_test_cycle": {
        const { testPlanId, testCycleName } = args as {
          testPlanId: string;
          testCycleName: string;
        };
        const data = await synapseClient.getTestRunsInCycle(testPlanId, testCycleName);
        return formatSuccess(data);
      }

      case "get_test_case_steps": {
        const { testCaseKey } = args as { testCaseKey: string };
        const data = await synapseClient.getTestCaseSteps(testCaseKey);
        return formatSuccess(data);
      }

      case "add_test_step": {
        const { testCaseKey, step, stepData, expectedResult, tcId, sequenceNumber } = args as {
          testCaseKey: string;
          step: string;
          stepData?: string;
          expectedResult?: string;
          tcId?: string;
          sequenceNumber?: number;
        };
        const data = await synapseClient.addTestStep(testCaseKey, step, {
          stepData,
          expectedResult,
          tcId,
          sequenceNumber,
        });
        return formatSuccess({
          message: `Successfully added test step to ${testCaseKey}`,
          ...data,
        });
      }

      case "update_test_step": {
        const { testCaseKey, stepId, step, stepData, expectedResult, tcId, sequenceNumber } =
          args as {
            testCaseKey: string;
            stepId: string;
            step?: string;
            stepData?: string;
            expectedResult?: string;
            tcId?: string;
            sequenceNumber?: number;
          };
        const data = await synapseClient.updateTestStep(testCaseKey, stepId, {
          step,
          stepData,
          expectedResult,
          tcId,
          sequenceNumber,
        });
        return formatSuccess({
          message: `Successfully updated test step ${stepId} in ${testCaseKey}`,
          ...data,
        });
      }

      case "delete_test_step": {
        const { testCaseKey, stepId, sequenceNumber } = args as {
          testCaseKey: string;
          stepId: string;
          sequenceNumber?: number;
        };
        const data = await synapseClient.deleteTestStep(testCaseKey, stepId, sequenceNumber);
        return formatSuccess({
          message: `Successfully deleted test step ${stepId} from ${testCaseKey}`,
          ...data,
        });
      }

      case "get_linked_test_cases": {
        const { requirementKey } = args as { requirementKey: string };
        const data = await synapseClient.getLinkedTestCases(requirementKey);
        return formatSuccess(data);
      }

      case "create_test_case": {
        const { project, summary, description, priority, region, labels, requirementKey, testSteps } =
          args as {
            project: string;
            summary: string;
            description?: string;
            priority?: string;
            region?: string;
            labels?: string[];
            requirementKey?: string;
            testSteps: Array<{
              step: string;
              stepData?: string;
              expectedResult?: string;
            }>;
          };
        const data = await synapseClient.createTestCase(project, summary, testSteps, {
          description,
          priority,
          region,
          labels,
          requirementKey,
        });
        return formatSuccess({
          message: `Successfully created test case ${data.testCaseKey}`,
          ...data,
        });
      }

      case "add_test_cases_to_test_plan": {
        const { testPlanId, testCaseKeys } = args as {
          testPlanId: string;
          testCaseKeys: string[];
        };
        const data = await synapseClient.addTestCasesToPlan(testPlanId, testCaseKeys);
        return formatSuccess({
          message: `Successfully added ${testCaseKeys.length} test case(s) to test plan ${testPlanId}`,
          testPlanId,
          testCaseKeys,
          response: data,
        });
      }

      case "remove_test_cases_from_test_plan": {
        const { testPlanId, testCaseKeys } = args as {
          testPlanId: string;
          testCaseKeys: string[];
        };
        const results = await synapseClient.removeTestCasesFromPlan(testPlanId, testCaseKeys);
        const successCount = results.filter((r) => r.status === "success").length;
        return formatSuccess({
          message: `Removed ${successCount} of ${testCaseKeys.length} test cases from ${testPlanId}`,
          testPlanId,
          results,
        });
      }

      case "update_test_run_status": {
        const { testRunId, status, comment, executedBy } = args as {
          testRunId: string;
          status: string;
          comment?: string;
          executedBy?: string;
        };
        const data = await synapseClient.updateTestRunStatus(testRunId, status, comment, executedBy);
        return formatSuccess({
          message: `Successfully updated test run ${testRunId} status to ${status}`,
          testRunId,
          status,
          response: data,
        });
      }

      case "update_test_run_result_in_cycle": {
        const { testPlanId, testCycleName, testCaseKey, result, comment } = args as {
          testPlanId: string;
          testCycleName: string;
          testCaseKey: string;
          result: string;
          comment?: string;
        };
        const data = await synapseClient.updateTestRunResultInCycle(
          testPlanId,
          testCycleName,
          testCaseKey,
          result,
          comment
        );
        return formatSuccess({
          message: `Successfully updated test run result for ${testCaseKey} in cycle '${testCycleName}' to ${result}`,
          testPlanId,
          testCycleName,
          testCaseKey,
          result,
          response: data,
        });
      }

      case "create_test_cycle": {
        const { testPlanId, cycleName, environment, plannedStartDate, plannedEndDate, preloadRuns } =
          args as {
            testPlanId: string;
            cycleName: string;
            environment?: string;
            plannedStartDate?: string;
            plannedEndDate?: string;
            preloadRuns?: string;
          };
        const data = await synapseClient.createTestCycle(testPlanId, cycleName, {
          environment,
          plannedStartDate,
          plannedEndDate,
          preloadRuns,
        });
        return formatSuccess({
          message: `Successfully created test cycle '${cycleName}' in test plan ${testPlanId}`,
          testPlanId,
          cycleName,
          response: data,
        });
      }

      case "add_test_cases_to_test_cycle": {
        const { testPlanId, testCycleName, testCaseKeys } = args as {
          testPlanId: string;
          testCycleName: string;
          testCaseKeys: string[];
        };
        const data = await synapseClient.addTestCasesToCycle(testPlanId, testCycleName, testCaseKeys);
        return formatSuccess({
          message: `Successfully added ${testCaseKeys.length} test case(s) to test cycle '${testCycleName}'`,
          testPlanId,
          testCycleName,
          testCaseKeys,
          response: data,
        });
      }

      default:
        return formatError(name, new Error(`Unknown tool: ${name}`));
    }
  } catch (error: any) {
    return formatError(name, error);
  }
});

// ============================================================================
// Section 8: Utility Functions
// ============================================================================

function formatSuccess(data: any): ToolResponse {
  return {
    content: [{ type: "text", text: JSON.stringify(data, null, 2) }],
  };
}

function formatError(toolName: string, error: any): ToolResponse {
  const axiosErr = error as AxiosError;
  const statusCode = axiosErr.response?.status;
  const isRetryable = statusCode === 429 || statusCode === 503;

  const errorResponse = {
    success: false,
    error: error.message || String(error),
    statusCode: statusCode || null,
    tool: toolName,
    retryable: isRetryable,
    details: axiosErr.response?.data || null,
  };

  return {
    content: [{ type: "text", text: JSON.stringify(errorResponse, null, 2) }],
    isError: true,
  };
}

function resolveRegionField(
  project: string,
  region: string
): { fieldId: string; valueId: string } | null {
  const projectConfig = config.regionMap[project];
  if (projectConfig) {
    const valueId = projectConfig.values[region.toUpperCase()];
    if (valueId) {
      return { fieldId: projectConfig.field, valueId };
    }
    // Try GLOBAL as fallback
    const globalId = projectConfig.values["GLOBAL"];
    if (globalId) {
      return { fieldId: projectConfig.field, valueId: globalId };
    }
  }
  return null;
}

// ============================================================================
// Server Startup
// ============================================================================

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error(`Jira MCP Server v1.0.0 running on stdio`);
  console.error(`  Base URL: ${config.baseUrl}`);
  console.error(`  API Version: ${config.apiVersion}`);
  console.error(`  Timeout: ${config.timeout}ms`);
  console.error(`  Max Retries: ${config.maxRetries}`);
  console.error(`  Tools: ${tools.length}`);
}

main().catch((error) => {
  console.error("Fatal error in main():", error);
  process.exit(1);
});
