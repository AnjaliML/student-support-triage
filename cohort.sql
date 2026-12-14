-- Decision at the end of day 27. Keep the first eligible presentation
-- per learner, breaking simultaneous module ties by code, before ranking.
WITH eligible AS (
    SELECT code_module, code_presentation, id_student,
           CASE WHEN date_unregistration BETWEEN 28 AND 55 THEN 1 ELSE 0 END AS event
    FROM registrations
    WHERE date_registration <= 27
      AND (date_unregistration > 27 OR date_unregistration IS NULL)
    QUALIFY row_number() OVER (
        PARTITION BY id_student ORDER BY code_presentation, code_module
    ) = 1
),
daily AS (
    SELECT code_module, code_presentation, id_student, date AS day_number,
           sum(sum_click) AS clicks
    FROM activity
    WHERE date BETWEEN 0 AND 27 AND sum_click > 0
    GROUP BY ALL
)
SELECT e.*,
       coalesce(27 - max(day_number), 28) AS gap,
       count(day_number) AS active_days,
       count(day_number) FILTER (WHERE day_number BETWEEN 0 AND 6) AS week1,
       count(day_number) FILTER (WHERE day_number BETWEEN 7 AND 13) AS week2,
       count(day_number) FILTER (WHERE day_number BETWEEN 14 AND 20) AS week3,
       count(day_number) FILTER (WHERE day_number BETWEEN 21 AND 27) AS week4,
       coalesce(sum(clicks), 0)::BIGINT AS clicks,
       coalesce(sum(clicks) FILTER (WHERE day_number >= 21), 0)::BIGINT AS recent_clicks
FROM eligible e LEFT JOIN daily USING (code_module, code_presentation, id_student)
GROUP BY ALL
ORDER BY code_presentation, id_student
