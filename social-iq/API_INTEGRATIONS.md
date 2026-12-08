# SOCIAL IQ — API Integration Feasibility Matrix

| Platform / Service | Auth Method | Available Authorized Data | Key Limitations & Rate Limits | Fallback / Honest Mode Behavior |
|---|---|---|---|---|
| **YouTube Data & Analytics API** | OAuth 2.0 | Channel stats, video views, watch time, retention, traffic sources, public channel search | Quota: 10,000 units/day; Analytics API requires channel owner OAuth | Public channel metadata via Data API / web check; private retention marked `Unavailable (Connect YouTube OAuth)` |
| **Instagram Graph API** | Meta OAuth 2.0 (Business/Creator linked to FB Page) | Media insights, reach, impressions, saves, shares, Reels plays, follower demographics | Personal accounts unsupported; 200 calls/user/hour; Stories expire after 24h | Public bio/grid status only; Insights marked `Unavailable (Connect Meta OAuth)` |
| **Facebook Pages API** | Meta OAuth 2.0 | Page impressions, engaged users, Reels plays, post clicks, Page fans | Organic Page reach limited; Groups API restricted; requires App Review for `pages_read_engagement` | Public Page header only; Insights marked `Unavailable (Connect Meta OAuth)` |
| **LinkedIn Marketing / Community Management API** | OAuth 2.0 | Company Page followers, post impressions, clicks, engagement, Ad Analytics | Strict Partner/App Review required; personal profile analytics API restricted | Manual export/CSV upload or authorized Page OAuth |
| **TikTok Display / Research API** | OAuth 2.0 | User profile, video list, views, likes, comments, shares | Research API requires academic/approved access; rate-limited | Authorized creator OAuth or CSV import |
| **X (Twitter) API v2** | OAuth 2.0 PKCE | Tweets, public metrics, mentions, follower counts | Free tier severely capped; Basic/Pro paid tiers needed for listening & search | Paid tier required for automated listening |
| **Apollo.io API** | API Key (Server-side) | B2B company/contact enrichment, domain search, job titles | Credit-based rate limits | Workspace-scoped CRM CSV import + public directory discovery |
| **Gemini API** | API Key (Server-side) | Strategy synthesis, multilingual copywriting, RAG grounding, structured JSON outputs | Token/RPM quotas; must ground claims in workspace KB | Configurable modular provider interface + deterministic fallback |
