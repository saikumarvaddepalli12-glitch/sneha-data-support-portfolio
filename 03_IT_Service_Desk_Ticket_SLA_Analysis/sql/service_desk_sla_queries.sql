-- IT Service Desk Ticket & SLA Resolution Analysis (SQL Queries)

CREATE TABLE service_desk_tickets (
    ticket_id      VARCHAR(20) PRIMARY KEY,
    created_date   DATE NOT NULL,
    created_hour   CHAR(5),
    priority       VARCHAR(20),
    category       VARCHAR(60),
    channel        VARCHAR(30),
    assigned_agent VARCHAR(30),
    sla_target_hrs DECIMAL(6, 2),
    resolution_hrs DECIMAL(6, 2),
    sla_status     VARCHAR(20),
    escalated_l2   CHAR(3),
    reopened       CHAR(3),
    csat_score     INT
);

-- 1. Overall SLA Compliance, MTTR, Escalation & CSAT
SELECT
    COUNT(*) AS total_tickets,
    SUM(CASE WHEN sla_status = 'Met' THEN 1 ELSE 0 END) AS sla_met,
    ROUND(100.0 * SUM(CASE WHEN sla_status = 'Met' THEN 1 ELSE 0 END) / COUNT(*), 2) AS sla_compliance_pct,
    ROUND(AVG(resolution_hrs), 2) AS avg_mttr_hrs,
    ROUND(100.0 * SUM(CASE WHEN escalated_l2 = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS escalation_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN reopened = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS reopen_rate_pct,
    ROUND(AVG(csat_score), 2) AS avg_csat
FROM service_desk_tickets;

-- 2. SLA Compliance & MTTR by Priority
SELECT
    priority,
    COUNT(*) AS tickets,
    ROUND(AVG(sla_target_hrs), 1) AS sla_target_hrs,
    ROUND(AVG(resolution_hrs), 2) AS avg_resolution_hrs,
    ROUND(100.0 * SUM(CASE WHEN sla_status = 'Met' THEN 1 ELSE 0 END) / COUNT(*), 2) AS sla_met_pct
FROM service_desk_tickets
GROUP BY priority
ORDER BY priority;

-- 3. Top Incident Categories Driving Breaches & Escalations
SELECT
    category,
    COUNT(*) AS total_tickets,
    SUM(CASE WHEN sla_status = 'Breached' THEN 1 ELSE 0 END) AS breaches,
    ROUND(100.0 * SUM(CASE WHEN sla_status = 'Breached' THEN 1 ELSE 0 END) / COUNT(*), 2) AS breach_rate_pct,
    SUM(CASE WHEN escalated_l2 = 'Yes' THEN 1 ELSE 0 END) AS l2_escalations
FROM service_desk_tickets
GROUP BY category
ORDER BY total_tickets DESC;

-- 4. Agent Workload & Resolution Performance
SELECT
    assigned_agent,
    COUNT(*) AS handled_tickets,
    ROUND(AVG(resolution_hrs), 2) AS avg_resolution_hrs,
    ROUND(100.0 * SUM(CASE WHEN sla_status = 'Met' THEN 1 ELSE 0 END) / COUNT(*), 2) AS sla_met_pct,
    ROUND(AVG(csat_score), 2) AS avg_csat
FROM service_desk_tickets
GROUP BY assigned_agent
ORDER BY sla_met_pct DESC, avg_csat DESC;

-- 5. Ticket Volume by Support Channel
SELECT
    channel,
    COUNT(*) AS tickets,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS channel_share_pct,
    ROUND(AVG(resolution_hrs), 2) AS avg_resolution_hrs
FROM service_desk_tickets
GROUP BY channel
ORDER BY tickets DESC;

-- 6. Peak Ticket Hours (Staffing Insight)
SELECT
    created_hour,
    COUNT(*) AS ticket_count
FROM service_desk_tickets
GROUP BY created_hour
ORDER BY ticket_count DESC
LIMIT 5;

-- 7. Impact of SLA Breach on CSAT Score
SELECT
    sla_status,
    COUNT(*) AS tickets,
    ROUND(AVG(csat_score), 2) AS avg_csat,
    SUM(CASE WHEN reopened = 'Yes' THEN 1 ELSE 0 END) AS reopened_count
FROM service_desk_tickets
GROUP BY sla_status;
