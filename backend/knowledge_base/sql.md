# SQL Reference Notes

## Query execution order
A SELECT is written as SELECT, FROM, WHERE, GROUP BY, HAVING, ORDER BY, LIMIT, but logically evaluated in this order: FROM / JOIN, WHERE, GROUP BY, HAVING, SELECT, DISTINCT, ORDER BY, LIMIT. That is why a column alias defined in SELECT cannot be used in WHERE, but can be used in ORDER BY.

## WHERE vs HAVING
WHERE filters individual rows before grouping and cannot use aggregate functions. HAVING filters groups after GROUP BY and can use aggregates such as `COUNT(*) > 5`.

## Joins
INNER JOIN returns rows that match in both tables. LEFT JOIN returns all rows from the left table plus matches from the right (NULLs when there is no match). RIGHT JOIN is the mirror image. FULL OUTER JOIN returns all rows from both (MySQL emulates it with LEFT JOIN UNION RIGHT JOIN). CROSS JOIN returns the Cartesian product. A self join joins a table to itself, e.g. employees with their managers.

```sql
SELECT e.name AS employee, m.name AS manager
FROM employees e
LEFT JOIN employees m ON e.manager_id = m.id;
```

## Aggregate functions and GROUP BY
COUNT, SUM, AVG, MIN, MAX summarise groups. `COUNT(*)` counts rows, `COUNT(col)` ignores NULLs. Every non-aggregated column in SELECT must appear in GROUP BY.

## Subqueries and CTEs
A subquery is a query nested inside another. A correlated subquery references the outer query and runs per row. Common Table Expressions (`WITH name AS (...)`) make complex queries readable; recursive CTEs handle hierarchies.

## Window functions
Window functions compute values across related rows without collapsing them: `ROW_NUMBER()`, `RANK()` (gaps after ties), `DENSE_RANK()` (no gaps), `LAG()`, `LEAD()`, `SUM() OVER (PARTITION BY ... ORDER BY ...)`.

```sql
-- Second highest salary per department
SELECT department, name, salary
FROM (
  SELECT department, name, salary,
         DENSE_RANK() OVER (PARTITION BY department ORDER BY salary DESC) AS rnk
  FROM employees
) t
WHERE rnk = 2;
```

## DELETE vs TRUNCATE vs DROP
DELETE removes selected rows (WHERE allowed), is logged row by row and can be rolled back inside a transaction. TRUNCATE removes all rows quickly, resets auto-increment and is DDL in MySQL (implicit commit). DROP removes the table structure and data entirely.

## UNION vs UNION ALL
UNION combines result sets and removes duplicates (extra sort/hash cost). UNION ALL keeps duplicates and is faster.

## Indexes
An index (usually a B+ tree) speeds up lookups, joins and ORDER BY on the indexed columns at the cost of slower writes and extra storage. A composite index on (a, b) helps queries filtering on a, or on a and b, but not on b alone (leftmost prefix rule). Functions on an indexed column (`WHERE YEAR(created_at) = 2024`) prevent index use; rewrite as a range. Use `EXPLAIN` to see whether a query uses an index.

## Constraints
PRIMARY KEY (unique and not null), FOREIGN KEY (referential integrity, with ON DELETE CASCADE / SET NULL), UNIQUE, NOT NULL, CHECK, DEFAULT.

## SQL injection
Never build SQL by concatenating user input. Use parameterised queries / prepared statements (`cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))`) or an ORM, which send data separately from the SQL text.

## NULL handling
NULL means unknown: `NULL = NULL` is not true; use `IS NULL` / `IS NOT NULL`. `COALESCE(a, b)` returns the first non-null value. Aggregates ignore NULLs (except COUNT(*)).
