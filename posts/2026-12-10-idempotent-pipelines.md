---
title: "Idempotent pipelines: design every job to survive a rerun"
subtitle: "The first question to ask about any data job is what happens when it runs twice."
date: 2026-12-10
description: "What idempotency means for data pipelines, why append-only loads double count, and three patterns that make reruns safe."
tags: [Data Engineering, Pipelines, Reliability]
topics: [idempotent-pipelines]
---

Every pipeline gets rerun eventually. A scheduler retries after a timeout. An engineer backfills last week. A deploy restarts a half-finished job. If a rerun changes the result, you have a bug that nobody notices until a number looks wrong in a report.

A job is **idempotent** when running it once or many times on the same input produces the same output. This is the property I check first.

## The failure: append without a key

Here is a daily load that appends staging rows to a target table:

```sql
INSERT INTO daily_naive SELECT * FROM staging;
```

Run it twice on two staged rows (revenue 100 and 50) and the table holds **4 rows with 300 revenue** instead of 2 rows with 150. Nothing errors. The total is simply double.

## Pattern 1: upsert on a business key

Give the target a natural key and make the write a merge:

```sql
CREATE TABLE daily_sales(
  sale_date text, store int, revenue real,
  PRIMARY KEY (sale_date, store)
);

INSERT INTO daily_sales
SELECT * FROM staging WHERE true
ON CONFLICT (sale_date, store) DO UPDATE SET revenue = excluded.revenue;
```

I ran this twice against the same staging data. The table still held exactly two rows: `(2026-04-01, 1, 100)` and `(2026-04-01, 2, 50)`. In a warehouse or lakehouse you would write the same idea as a `MERGE` statement.

## Pattern 2: overwrite the partition for the run date

For large fact tables, replace the whole partition instead of merging row by row. A rerun for 2026-04-01 deletes and rewrites exactly that day. Table formats such as Delta Lake, Iceberg and Hudi support this with dynamic partition overwrite or transactional replace.

## Pattern 3: make outputs deterministic

Do not put wall-clock time or random values into keys. If a job generates `uuid()` for each row on every run, a rerun creates new keys and defeats pattern 1. Derive keys from the data, for example a hash of the business key.

## How to test it

Run the job twice on the same input and diff the output. If the diff is not empty, the job is not idempotent. Put that check in CI for any pipeline that matters.

## Related questions you will be asked

- How do you backfill safely? Run an idempotent job over a date range, into a shadow table first, and reconcile before swapping.
- How do you handle late data? Recompute the last N days of partitions on every run.
- What about streaming? Use at-least-once delivery with an idempotent sink. It is simpler than chasing exactly-once everywhere.

Design for the rerun from day one. It is cheaper than debugging the first double-counted dashboard.
