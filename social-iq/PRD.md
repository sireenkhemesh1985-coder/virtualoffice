# SOCIAL IQ — Product Requirements Document (PRD)

## 1. Product Vision
**SOCIAL IQ** is a multi-tenant, AI-powered Social Media Intelligence & Growth Platform that turns authorized social, audience, competitor, and CRM data into explainable, human-approved marketing and revenue decisions.

## 2. Target Users & Workspace Modes
- **Corporate Brand Management** (e.g., MedTech / B2B enterprise with strict compliance gates)
- **Personal Branding** (Founder / Executive LinkedIn & thought leadership)
- **Agency & Client Management** (Isolated client workspaces)
- **B2B & B2C Marketing** / **Industry-Specific Marketing**

Every workspace enforces strict tenant isolation across: social accounts, OAuth tokens, brand guidelines, knowledge base (`pgvector`), AI agent memory, competitors, objectives, content calendars, analytics, and approval workflows.

## 3. Core Functional Modules
1. **Executive Intelligence Dashboard**: Followers/growth, engagement rate, reach/impressions, retention, website traffic, leads, conversion rate, campaign ROI, brand health, competitor benchmarks, AI recommendations, date/platform/period filters, drill-down, PDF/CSV export.
2. **Social Media Analytics**: LinkedIn, Instagram, Facebook, YouTube, TikTok, X (authorized OAuth 2.0 only); account/post/format performance, optimal posting windows, organic vs. paid, follower gain/loss, correlation vs. causation explanations.
3. **Competitor Intelligence**: Public follower stats, cadence, engagement, formats, positioning, SWOT, positioning matrices, content gaps (never fabricating private metrics).
4. **AI Growth Strategist**: Daily, weekly, 30/60/90-day plans, geographic expansion, underperforming account recovery; ranked by impact, confidence, cost, effort, risk, and evidence.
5. **AI Content Studio**: Multi-format & multilingual (EN, TR, AR, ES, FR, DE, RU) generation with transparent quality scoring (not fake virality scores).
6. **Personal Branding Intelligence**: LinkedIn headline/bio audit, authority pillars, networking & portfolio visibility.
7. **Trend Radar & Social Listening**: Authorized industry trends, keywords, brand mentions, sentiment, reputation risk, with source URLs, dates, relevance, and confidence.
8. **Audience Intelligence**: Geography, language, industry, interests, behavior, B2B ICPs (no unsupported sensitive-attribute inference).
9. **AI Marketing Department (11 Specialists + Strategy Room)**:
   - AI Social Media Director, Social Media Data Analyst, Competitor Intelligence Analyst, Growth Strategist, Content Creator, Creative Director, Audience Intelligence Analyst, Paid Advertising Specialist, Trend Researcher, Social Media Manager, Compliance & Quality Officer.
10. **Content Calendar & Publishing**: Drag-and-drop daily/weekly/monthly calendar, platform previews, drafts, scheduled queue, mandatory human approval before publishing.
11. **Data Science & Predictive Analytics**: Time-series forecasting (conservative/realistic/optimistic + prediction intervals), anomaly detection, clustering, sentiment, explainable AI (never presenting forecasts as historical actuals).
12. **Marketing Decision Support System (MCDA)**: Weighted multi-criteria opportunity scoring, sensitivity analysis, explainable rankings.
13. **B2B Lead Intelligence**: CRM & Apollo.io integration, lead scoring, social-to-CRM attribution, human-approved outreach.
14. **Human-in-the-Loop Governance**: Central Approval Center for publishing, external DMs/emails, ad launches/budget increases, CRM writes, and MedTech/regulated claims + full audit trail.

## 4. Non-Negotiable Data Integrity Rules
- Every chart/KPI must display: **Data Source**, **Last Sync Timestamp**, **Data Availability**, **Actual vs. Estimated**, **Missing Info**, and **Methodology**.
- Explicit **Demo Mode** vs. **Live Mode** banner; never silently substitute mock data for unavailable API data.
