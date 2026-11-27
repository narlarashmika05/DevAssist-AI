# DBMS Reference Notes

## DBMS vs file system
A DBMS manages data with reduced redundancy, consistency through constraints, concurrent access control, security, backup and recovery, and a query language. A relational DBMS (RDBMS) stores data in tables (relations) of rows (tuples) and columns (attributes).

## Keys
Super key: any set of attributes that uniquely identifies a row. Candidate key: a minimal super key. Primary key: the chosen candidate key (unique, not null). Alternate key: candidate keys not chosen. Foreign key: an attribute referencing another table's primary key, enforcing referential integrity. Composite key: a key made of more than one column.

## ER model
The entity-relationship model describes entities (strong and weak), attributes (simple, composite, multivalued, derived) and relationships with cardinality (1:1, 1:N, M:N) and participation (total or partial). An M:N relationship becomes a separate junction table in the relational schema.

## Normalisation
Normalisation organises tables to reduce redundancy and avoid insertion, update and deletion anomalies.
- 1NF: every column holds atomic values; no repeating groups.
- 2NF: 1NF and no partial dependency (no non-key attribute depends on part of a composite key).
- 3NF: 2NF and no transitive dependency (non-key attributes depend only on the key).
- BCNF: for every functional dependency X -> Y, X is a super key. BCNF is stricter than 3NF.
Denormalisation deliberately adds redundancy to speed up reads.

## Functional dependencies
A functional dependency X -> Y means that the value of X determines the value of Y. Armstrong's axioms (reflexivity, augmentation, transitivity) derive all dependencies. The closure of an attribute set helps find candidate keys.

## Transactions and ACID
A transaction is a unit of work that must be:
- Atomic: all operations succeed or none do (rollback on failure).
- Consistent: moves the database from one valid state to another.
- Isolated: concurrent transactions do not interfere.
- Durable: once committed, changes survive crashes (write-ahead logging).

## Concurrency problems and isolation levels
Dirty read: reading uncommitted data. Non-repeatable read: the same row returns different values within a transaction. Phantom read: a repeated query returns new rows. Isolation levels: Read Uncommitted (allows all three), Read Committed (prevents dirty reads), Repeatable Read (also prevents non-repeatable reads; MySQL InnoDB default), Serializable (prevents all, lowest concurrency).

## Concurrency control
Two-phase locking (2PL): a transaction acquires locks in a growing phase and releases them in a shrinking phase, guaranteeing conflict-serializable schedules. Shared (read) and exclusive (write) locks. Deadlocks are handled by detection (wait-for graph) or prevention (wait-die, wound-wait). MVCC (multi-version concurrency control) lets readers see a snapshot without blocking writers.

## Indexing
Indexes speed up searches. Primary (clustered) index: the table data is stored in index order (one per table; InnoDB clusters by primary key). Secondary (non-clustered) index: a separate structure pointing to rows. B+ trees keep data in leaves linked for range scans and stay balanced, giving O(log n) lookups. Hash indexes support equality lookups only.

## Relational algebra
Selection (sigma) filters rows, projection (pi) chooses columns, union, set difference, Cartesian product, rename, and join (natural join, theta join). SQL queries are translated into relational algebra and optimised.

## Recovery
Logs record changes before they are applied (write-ahead logging). Checkpoints limit how much log must be replayed. After a crash, committed transactions are redone and uncommitted ones are undone.

## SQL vs NoSQL
SQL databases have fixed schemas, strong consistency and joins. NoSQL databases (document, key-value, column-family, graph) offer flexible schemas and horizontal scaling, often with eventual consistency. The CAP theorem states that during a network partition a distributed system must choose between consistency and availability.
