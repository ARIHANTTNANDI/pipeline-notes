---
title: "NOT IN vs NOT EXISTS: the NULL trap that silently returns zero rows"
subtitle: "A one-line SQL mistake that produces an empty result and no error."
date: 2026-12-11
description: "Why NOT IN returns nothing when the subquery contains a NULL, how to prove it, and the safe pattern to use instead."
tags: [SQL, Data Quality, Interviews]
---

You write a query to find customers who have never placed an order. It runs. It returns zero rows. No error, no warning. You assume everyone has ordered and move on.

That is the `NOT IN` trap, and it is worth understanding properly, because it also shows up in interviews.

## Reproduce it

Three customers, and an orders table where one row has no customer attached (a guest checkout, say).

```sql
CREATE TABLE customers(id int PRIMARY KEY, name text);
INSERT INTO customers VALUES (1,'Ria'),(2,'Sam'),(3,'Tia');

CREATE TABLE orders(order_id int, customer_id int);
INSERT INTO orders VALUES (10,1),(11,NULL),(12,2);
```

Tia has never ordered. Let's ask for her:

```sql
SELECT name FROM customers
WHERE id NOT IN (SELECT customer_id FROM orders);
```

Result on SQLite 3.53: **zero rows.** Tia is missing.

## Why it happens

SQL uses three-valued logic: true, false and unknown. `id NOT IN (1, NULL, 2)` expands to `id <> 1 AND id <> NULL AND id <> 2`. Comparing anything to `NULL` yields *unknown*, and `true AND unknown` is unknown. A `WHERE` clause only keeps rows where the condition is true, so every row is dropped.

One NULL in the subquery is enough to empty the whole result.

## The safe patterns

`NOT EXISTS` handles NULLs correctly because it only asks whether a matching row exists:

```sql
SELECT name
FROM customers c
WHERE NOT EXISTS (
  SELECT 1 FROM orders o WHERE o.customer_id = c.id
);
```

Result: `Tia`.

If you prefer `NOT IN`, filter the NULLs out of the subquery:

```sql
SELECT name FROM customers
WHERE id NOT IN (SELECT customer_id FROM orders WHERE customer_id IS NOT NULL);
```

Result: `Tia`. A `LEFT JOIN ... WHERE o.customer_id IS NULL` also works.

## A habit worth keeping

Whenever you write an anti-join, ask one question: *can the column in my subquery be NULL?* If the answer is "maybe", use `NOT EXISTS`. It costs nothing and removes the whole class of bug.

In an interview, say this out loud. Naming the NULL behaviour before you are asked is exactly the kind of edge-case thinking interviewers look for.
