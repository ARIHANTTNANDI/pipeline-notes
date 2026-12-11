---
title: "Gaps and islands in SQL: finding streaks with one subtraction"
subtitle: "A pattern for consecutive-day streaks, sessions and uptime windows."
date: 2026-12-09
description: "How to find consecutive-day streaks in SQL by subtracting a row number from a date, with a worked example and dialect notes."
tags: [SQL, Window Functions, Interviews]
topics: [sql-window-functions]
---

"For each user, list every streak of consecutive login days." This is the classic **gaps and islands** problem. It looks like it needs a loop. It needs one subtraction.

## The data

```sql
CREATE TABLE logins(user_id int, d text);
INSERT INTO logins VALUES
  (1,'2026-04-01'),(1,'2026-04-02'),(1,'2026-04-03'),
  (1,'2026-04-05'),(1,'2026-04-06');
```

User 1 logged in on April 1, 2, 3, then skipped the 4th, then April 5 and 6. We expect two streaks: 3 days and 2 days.

## The trick

Number the rows per user in date order, then subtract that number from the date. Within one streak, the date goes up by one and the row number goes up by one, so the difference stays **constant**. When a day is skipped, the date jumps but the row number does not, and the constant changes.

I computed the difference for the data above (SQLite stores it as a Julian day number):

| date | difference |
|---|---|
| 2026-04-01 | 2461130.5 |
| 2026-04-02 | 2461130.5 |
| 2026-04-03 | 2461130.5 |
| 2026-04-05 | 2461131.5 |
| 2026-04-06 | 2461131.5 |

Same constant means same streak. Now group by it.

## The query

```sql
WITH g AS (
  SELECT user_id, d,
         julianday(d)
           - ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY d) AS grp
  FROM logins
)
SELECT user_id, MIN(d) AS streak_start, MAX(d) AS streak_end, COUNT(*) AS days
FROM g
GROUP BY user_id, grp
ORDER BY streak_start;
```

Output:

| user_id | streak_start | streak_end | days |
|---|---|---|---|
| 1 | 2026-04-01 | 2026-04-03 | 3 |
| 1 | 2026-04-05 | 2026-04-06 | 2 |

## Two things that break it

1. **Duplicate days.** Two logins on the same day make the row number run ahead of the date and split a streak. Use `SELECT DISTINCT user_id, d` first.
2. **Date arithmetic differs by engine.** The idea is identical everywhere, only the date function changes. In Postgres use `d::date - (ROW_NUMBER() OVER (...))::int`. In Snowflake use `DATEADD(day, -ROW_NUMBER() OVER (...), d)`. In BigQuery use `DATE_SUB(d, INTERVAL ROW_NUMBER() OVER (...) DAY)`.

## Where else it applies

Sessionization, uptime windows, consecutive failed jobs, subscription periods, and any question that says "consecutive". When you see that word, think of this pattern before you think of a loop.
