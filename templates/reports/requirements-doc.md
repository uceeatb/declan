# Requirements Document Template

Use this structure when generating requirements documents via `/requirements`.

---

## [Feature/Initiative Name] — Requirements Specification

**Version:** [1.0]
**Date:** [Date]
**Author:** [Name]
**Status:** [Draft / In Review / Approved]

### 1. Executive Summary
[2-3 paragraphs: what we're building, why, and the expected business impact]

### 2. Problem Statement
[What pain point or opportunity drives this work]

### 3. Scope

#### In Scope
- [Feature/capability included]
- [Feature/capability included]

#### Out of Scope
- [Explicitly excluded — and why]
- [Explicitly excluded — and why]

### 4. Users & Stakeholders
| Role | Description | Key Needs |
|------|-------------|-----------|
| [User type] | [Who they are] | [What they need] |

### 5. Functional Requirements
| ID | Requirement | Priority | Acceptance Criteria |
|----|------------|----------|-------------------|
| FR-001 | [What the system must do] | [Must/Should/Could] | [How to verify] |
| FR-002 | [What the system must do] | [Must/Should/Could] | [How to verify] |

### 6. Non-Functional Requirements
| ID | Requirement | Target | Measurement |
|----|------------|--------|-------------|
| NFR-001 | Performance | [e.g., < 200ms response] | [How to test] |
| NFR-002 | Availability | [e.g., 99.9% uptime] | [Monitoring] |
| NFR-003 | Security | [e.g., SOC2 compliant] | [Audit method] |

### 7. Data Requirements
- **Sources:** [Where data comes from]
- **Volume:** [Expected data size/throughput]
- **Quality:** [Quality standards, validation rules]
- **Retention:** [How long data is kept]

### 8. Assumptions & Constraints
| Type | Description |
|------|-------------|
| Assumption | [What we're assuming to be true] |
| Constraint | [Hard limitation we must work within] |

### 9. Dependencies
| Dependency | Type | Owner | Status |
|-----------|------|-------|--------|
| [System/team] | [Technical/Organizational] | [Who] | [Status] |

### 10. Success Criteria
| Metric | Baseline | Target | Timeline |
|--------|----------|--------|----------|
| [KPI] | [Current] | [Goal] | [When] |

### 11. Open Questions
- [ ] [Unresolved question — assigned to whom, due when]

### 12. Appendix
[Additional diagrams, data samples, reference materials]
