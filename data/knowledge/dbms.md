# Database Management Systems (DBMS) and SQL interview notes

## Relational model and keys
A relational database stores data in tables (relations) made of rows (tuples) and columns (attributes). A super key is any set of columns that uniquely identifies a row. A candidate key is a minimal super key. The primary key is the candidate key chosen to identify rows; it must be unique and not null. An alternate key is a candidate key not chosen as primary. A composite key uses more than one column. A foreign key in one table refers to the primary key of another table and enforces referential integrity: you cannot insert an order for a customer that does not exist. ON DELETE CASCADE removes child rows when the parent is deleted; ON DELETE SET NULL keeps them but clears the reference.

## SQL basics
SELECT chooses columns, FROM names tables, WHERE filters rows before grouping, GROUP BY forms groups, HAVING filters groups after aggregation, ORDER BY sorts, and LIMIT restricts the number of rows. The logical order of evaluation is FROM, JOIN, WHERE, GROUP BY, HAVING, SELECT, DISTINCT, ORDER BY, LIMIT; this is why a column alias defined in SELECT cannot be used in WHERE. Aggregate functions are COUNT, SUM, AVG, MIN and MAX; COUNT(*) counts rows while COUNT(column) ignores NULLs. NULL means unknown: comparisons with = NULL are never true, so use IS NULL or IS NOT NULL.

## Joins
INNER JOIN returns rows that match in both tables. LEFT JOIN returns every row from the left table and matching rows from the right, with NULLs when there is no match; it is used to find rows with no partner (customers with no orders: LEFT JOIN orders and keep rows where orders.id IS NULL). RIGHT JOIN is the mirror image. FULL OUTER JOIN keeps unmatched rows from both sides. CROSS JOIN returns every combination. A self join joins a table to itself, for example employees with their managers: FROM employees e JOIN employees m ON e.manager_id = m.id.

## Subqueries, CTEs and window functions
A subquery is a query inside another query. A correlated subquery refers to the outer row and runs once per row. EXISTS checks whether a subquery returns any row. A common table expression (WITH name AS (...)) makes long queries readable and can be recursive. Window functions compute values across related rows without collapsing them: ROW_NUMBER(), RANK() and DENSE_RANK() OVER (PARTITION BY department ORDER BY salary DESC) rank salaries per department; DENSE_RANK gives the nth highest salary without gaps. SUM() OVER (ORDER BY date) gives a running total.

## Normalization
Normalization organises tables to reduce redundancy and avoid update, insert and delete anomalies.
- First normal form (1NF): every column holds atomic values and there are no repeating groups.
- Second normal form (2NF): 1NF and no partial dependency, meaning no non-key column depends on only part of a composite key.
- Third normal form (3NF): 2NF and no transitive dependency, meaning non-key columns depend only on the key, not on other non-key columns. Example: storing department_name in an employees table depends on department_id, so move it to a departments table.
- Boyce-Codd normal form (BCNF): for every functional dependency X → Y, X is a super key.
A functional dependency X → Y means the value of X determines the value of Y. Denormalization deliberately adds redundancy to speed up reads, for example in reporting tables, at the cost of harder updates.

## ER diagrams
An entity-relationship (ER) diagram models the data before building tables. Entities become tables, attributes become columns, and relationships connect entities with cardinality: one-to-one, one-to-many, or many-to-many. A many-to-many relationship (students and courses) needs a junction table (enrollments) holding both foreign keys. A weak entity cannot be identified without its owner entity. When converting an ER diagram, a one-to-many relationship puts the foreign key on the "many" side.

## Transactions and ACID
A transaction is a group of operations that succeed or fail together (BEGIN, COMMIT, ROLLBACK). ACID properties: Atomicity (all or nothing), Consistency (constraints hold before and after), Isolation (concurrent transactions do not interfere), and Durability (committed data survives crashes, usually through a write-ahead log). Concurrency problems: dirty read (reading uncommitted data), non-repeatable read (a row changes between two reads), and phantom read (new rows appear in a repeated range query). Isolation levels from weakest to strongest: Read Uncommitted, Read Committed, Repeatable Read, Serializable. Stronger isolation means fewer anomalies but less concurrency. Locks (shared for reading, exclusive for writing) and multi-version concurrency control (MVCC) implement isolation. A deadlock happens when two transactions wait for each other's locks; databases detect it and abort one.

## Indexing
An index is a separate structure, usually a B+ tree, that speeds up lookups from O(n) scans to O(log n). A clustered index stores the table rows in index order (one per table, often the primary key). A non-clustered index stores keys with pointers to rows. Composite indexes follow the leftmost-prefix rule: an index on (last_name, first_name) helps queries filtering on last_name but not on first_name alone. Indexes speed up reads but slow down inserts and updates and use storage, so index columns used often in WHERE, JOIN and ORDER BY. Use EXPLAIN to see whether a query uses an index.

## SQL vs NoSQL
Relational (SQL) databases offer fixed schemas, joins and strong consistency, and suit structured data with relationships, such as banking. NoSQL databases include document stores (MongoDB), key-value stores (Redis), wide-column stores (Cassandra) and graph databases (Neo4j). They offer flexible schemas and easy horizontal scaling and suit large volumes of varied data. The CAP theorem says a distributed system facing a network partition must choose between consistency and availability.

## Writing a good SQL answer in an interview
Clarify the schema and expected output first. Build the query step by step: FROM and JOIN, then WHERE, then GROUP BY and HAVING, then SELECT. Watch for NULLs, duplicates (use DISTINCT only when needed) and ties (RANK vs DENSE_RANK). Explain why you chose a join type.
