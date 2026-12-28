"""Curated library of 7 SriPrep skill courses, each with a structured 7-day track."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

PASSING_DAILY_SCORE = 60
PASSING_CAPSTONE_SCORE = 70

COURSES: list[dict[str, Any]] = [
    {
        "course_id": "python-foundations",
        "title": "Python Programming Foundations",
        "category": "Programming",
        "level": "Beginner",
        "daily_minutes": "15–20 min/day",
        "summary": (
            "Master core Python syntax, control flow, data structures, functions, modules, "
            "OOP basics, and debugging confidence through daily voice drills."
        ),
        "learning_outcomes": [
            "Write clean, readable Python using idiomatic types, loops, and functions.",
            "Choose between lists, tuples, sets, and dictionaries based on access patterns.",
            "Handle exceptions cleanly and structure code with classes and modules.",
            "Explain Python design decisions clearly during beginner coding interviews.",
        ],
        "passing_daily_score": PASSING_DAILY_SCORE,
        "passing_capstone_score": PASSING_CAPSTONE_SCORE,
        "days": [
            {
                "day_number": 1,
                "title": "Variables, Data Types & I/O",
                "objective": "Understand Python dynamic typing, core primitive types, and safe input parsing.",
                "micro_lesson": (
                    "Python uses dynamic typing, meaning variables bind to objects at runtime rather than "
                    "declaring fixed types upfront. The core built-in types you use every day are int, float, "
                    "str, bool, and NoneType. Understanding mutability early saves bugs: integers, floats, and "
                    "strings are immutable, so operations return new objects instead of editing values in place. "
                    "For user input, input() always returns a string, so numeric calculations require explicit "
                    "conversion with int() or float()—and invalid input raises ValueError. Prefer f-strings "
                    "for readable output formatting and use type() or isinstance() when inspecting unexpected "
                    "values during debugging. In interviews, highlight that dynamic typing speeds prototyping "
                    "while optional type hints improve clarity and static checking in larger projects."
                ),
                "key_terms": ["dynamic typing", "mutability", "ValueError", "f-string", "isinstance"],
                "sample_question": (
                    "What does Python's input() always return, and how do dynamic typing and immutability "
                    "affect numeric variables and strings?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 2,
                "title": "Conditions & Loops",
                "objective": "Write crisp branching logic and iteration without subtle off-by-one bugs.",
                "micro_lesson": (
                    "Control flow in Python relies on indentation and truthiness rules. Empty collections, "
                    "zero, None, and empty strings evaluate to False in if conditions, while non-empty values "
                    "evaluate to True. Combine checks using and, or, and not—remembering short-circuit "
                    "evaluation prevents errors such as dividing by zero after checking x != 0. Use for loops "
                    "when iterating directly over sequences or range(), and prefer enumerate() over manual "
                    "index counters. Reserve while loops for conditions whose iteration count is unknown ahead "
                    "of time, always ensuring the loop condition progresses toward termination. Use break to "
                    "exit early, continue to skip one iteration, and keep nested loops shallow so readability "
                    "and runtime performance stay healthy."
                ),
                "key_terms": ["truthiness", "short-circuit evaluation", "enumerate", "break", "continue"],
                "sample_question": (
                    "When should you prefer a for loop with enumerate() over a while loop, and how does "
                    "short-circuit evaluation help prevent runtime errors?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 3,
                "title": "Functions, Arguments & Scope",
                "objective": "Design modular functions with predictable arguments and safe variable scope.",
                "micro_lesson": (
                    "Functions isolate reusable logic behind a clear name, parameter list, and return value. "
                    "Python supports positional arguments, keyword arguments, default values, *args for "
                    "variable positional inputs, and **kwargs for keyword mappings. A classic interview pitfall "
                    "is using a mutable default argument like def add(item, bucket=[]); Python evaluates "
                    "defaults once at definition time, so all calls share that list. Use None as the default "
                    "and create a fresh list inside the function instead. Variable lookup follows the LEGB "
                    "rule: Local, Enclosing, Global, and Built-in. Favor returning values rather than mutating "
                    "global state so functions stay easy to test, compose, and debug in isolation."
                ),
                "key_terms": ["keyword arguments", "mutable default", "LEGB rule", "*args", "**kwargs"],
                "sample_question": (
                    "Why is a mutable default argument like bucket=[] risky in Python, and how does the LEGB "
                    "scope rule resolve variable names?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 4,
                "title": "Lists, Tuples, Sets & Dictionaries",
                "objective": "Pick the right built-in collection based on ordering, mutability, and lookup cost.",
                "micro_lesson": (
                    "Python's four core collections solve distinct problems. Lists are ordered and mutable, "
                    "ideal for dynamic sequences accessed by index. Tuples are ordered and immutable, great "
                    "for fixed records, function returns, or dictionary keys. Sets store unique hashable items "
                    "and support fast membership tests and mathematical operations like union and intersection. "
                    "Dictionaries map unique hashable keys to values with average O(1) lookup, insertion, and "
                    "deletion—and preserve insertion order in modern Python. Using dict.get(key, default) "
                    "avoids KeyError crashes. In interviews, explicitly explain why checking membership in a "
                    "set or dict is much faster than scanning a large list linearly."
                ),
                "key_terms": ["hashable", "O(1) lookup", "tuple", "set membership", "KeyError"],
                "sample_question": (
                    "Compare lists, tuples, sets, and dictionaries in terms of mutability, uniqueness, "
                    "and membership lookup speed."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 5,
                "title": "Strings, Comprehensions & Modules",
                "objective": "Transform text and collections concisely and organize reusable modules.",
                "micro_lesson": (
                    "Strings support slicing, splitting, joining, stripping, and case normalization—always "
                    "returning new strings because they are immutable. When concatenating many fragments, "
                    "prefer ''.join(parts) instead of repeated += inside loops. List, set, and dictionary "
                    "comprehensions express concise filtering and mapping in one readable line, while "
                    "generator expressions compute items lazily to save memory on large datasets. As scripts "
                    "grow, split cohesive helpers into modules and packages imported cleanly without circular "
                    "dependencies. Protect executable demo code with if __name__ == '__main__': so importing "
                    "your module for unit tests never triggers unwanted side effects."
                ),
                "key_terms": ["comprehension", "generator expression", "join()", "module", "__main__ guard"],
                "sample_question": (
                    "Why is ''.join() preferred over repeated += for building large strings, and what does "
                    "if __name__ == '__main__': prevent?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 6,
                "title": "OOP Basics & Exception Handling",
                "objective": "Model state and behavior safely using classes and targeted exception blocks.",
                "micro_lesson": (
                    "Object-oriented programming groups related data and methods inside a class. The __init__ "
                    "method initializes instance attributes via self, and __repr__ gives developers clear "
                    "debugging output. Keep classes focused and prefer composition over deep inheritance "
                    "hierarchies unless a genuine is-a relationship exists. For errors, catch specific "
                    "exceptions like FileNotFoundError or ValueError rather than bare except clauses, which "
                    "hide bugs and interrupt signals. Use try, except, else, and finally intentionally—and "
                    "prefer context managers (with open(...) as f:) so files, sockets, and database "
                    "connections always close reliably even when exceptions occur."
                ),
                "key_terms": ["__init__", "composition", "specific exception", "context manager", "finally"],
                "sample_question": (
                    "Why should you avoid bare except blocks in Python, and how do context managers improve "
                    "resource safety?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 7,
                "title": "Capstone Viva — Building & Debugging Clean Python Scripts",
                "objective": "Walk through designing, structuring, and debugging a small production-minded script.",
                "micro_lesson": (
                    "In real engineering work, writing Python that runs once is only the start; maintainable "
                    "scripts separate pure computation from input/output, validate edge cases early, and fail "
                    "with actionable error messages. Start by clarifying inputs, outputs, and failure modes "
                    "(empty files, bad formats, missing keys). Choose the cleanest data structure—sets for "
                    "deduplication, dictionaries for counting or grouping, generators for streaming lines. "
                    "Keep functions small and testable under an __main__ guard, log context instead of "
                    "swallowing exceptions, and verify assumptions with reproducible unit tests. For this "
                    "capstone, explain how you would structure and debug a CSV log parser end to end."
                ),
                "key_terms": ["separation of concerns", "edge cases", "traceback", "unit test", "data structure choice"],
                "sample_question": (
                    "Walk through how you would design, pick data structures for, handle errors in, and "
                    "debug a Python script that parses noisy CSV logs into summary counts."
                ),
                "is_capstone": True,
            },
        ],
    },
    {
        "course_id": "sql-dbms",
        "title": "SQL & DBMS Interview Mastery",
        "category": "Databases",
        "level": "Beginner–Intermediate",
        "daily_minutes": "15–20 min/day",
        "summary": (
            "Build rock-solid relational modeling, SQL querying, indexing, transaction isolation, "
            "and ACID reasoning for backend and analyst interviews."
        ),
        "learning_outcomes": [
            "Design normalized relational schemas using keys and integrity constraints.",
            "Write accurate GROUP BY, HAVING, JOIN, and subquery SQL queries.",
            "Explain B+ Tree indexes, covering indexes, and leftmost prefix rules.",
            "Reason clearly about ACID durability, MVCC, and SQL isolation anomalies.",
        ],
        "passing_daily_score": PASSING_DAILY_SCORE,
        "passing_capstone_score": PASSING_CAPSTONE_SCORE,
        "days": [
            {
                "day_number": 1,
                "title": "Relational Model, Keys & Constraints",
                "objective": "Model entities cleanly with primary, candidate, and foreign keys.",
                "micro_lesson": (
                    "Relational databases organize data into tables of rows (tuples) and typed columns "
                    "(attributes). A super key uniquely identifies a row; a candidate key is a minimal super "
                    "key; and the primary key is the chosen candidate key enforcing uniqueness and NOT NULL. "
                    "Foreign keys link child rows to valid parent rows to guarantee referential integrity, "
                    "preventing orphaned records on insert or delete. Additional constraints—UNIQUE, CHECK, "
                    "and DEFAULT—keep bad data out at the storage boundary rather than relying solely on "
                    "application code. Choose stable surrogate keys when natural keys change frequently."
                ),
                "key_terms": ["primary key", "candidate key", "foreign key", "referential integrity", "CHECK constraint"],
                "sample_question": (
                    "Explain the difference between a candidate key, primary key, and foreign key, and why "
                    "constraints belong in the database layer."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 2,
                "title": "Normalization (1NF–3NF) & Schema Design",
                "objective": "Eliminate redundancy and update anomalies using functional dependencies.",
                "micro_lesson": (
                    "Normalization structures tables to avoid insertion, update, and deletion anomalies. "
                    "First Normal Form (1NF) requires atomic column values with no repeating groups. Second "
                    "Normal Form (2NF) removes partial dependencies—every non-key column must depend on the "
                    "whole composite primary key, not just part of it. Third Normal Form (3NF) removes "
                    "transitive dependencies so non-key columns depend only on the key, not on another "
                    "non-key column. While 3NF minimizes duplicate data and keeps writes consistent, read-heavy "
                    "analytics sometimes intentionally denormalize to avoid expensive repeated joins."
                ),
                "key_terms": ["1NF", "2NF", "3NF", "update anomaly", "transitive dependency"],
                "sample_question": (
                    "Walk through 1NF, 2NF, and 3NF with an example of an update anomaly, and name one "
                    "case where controlled denormalization makes sense."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 3,
                "title": "SELECT, Filtering, GROUP BY & HAVING",
                "objective": "Distinguish row-level filtering from grouped aggregate filtering.",
                "micro_lesson": (
                    "SQL executes clauses logically in a different order than you write them: FROM and JOIN "
                    "first, then WHERE filters individual rows, GROUP BY forms buckets, aggregates like "
                    "COUNT/SUM/AVG compute per bucket, HAVING filters those groups, SELECT projects output, "
                    "and ORDER BY/LIMIT finalize presentation. That explains why you cannot reference an "
                    "aggregate inside WHERE or usually a SELECT alias inside WHERE. Be careful with NULLs: "
                    "COUNT(*) counts all rows including NULLs, whereas COUNT(col) skips NULLs, and equality "
                    "comparisons against NULL require IS NULL rather than = NULL."
                ),
                "key_terms": ["WHERE", "GROUP BY", "HAVING", "COUNT(*)", "IS NULL"],
                "sample_question": (
                    "What is the difference between WHERE and HAVING, and how do COUNT(*) and COUNT(column) "
                    "behave when NULL values exist?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 4,
                "title": "INNER/LEFT/SELF JOINs & Subqueries",
                "objective": "Combine related tables accurately without accidental row multiplication.",
                "micro_lesson": (
                    "INNER JOIN returns only rows matching in both tables. LEFT JOIN keeps every row from "
                    "the left table and fills unmatched right-side columns with NULL—critical for finding "
                    "missing relationships like users with zero orders. SELF JOIN links a table to itself, "
                    "ideal for hierarchies such as employee-to-manager mappings. Watch filter placement: "
                    "moving a right-table condition from ON into WHERE turns a LEFT JOIN into an effective "
                    "INNER JOIN. Use CTEs (WITH blocks) or EXISTS for readable subqueries, remembering that "
                    "EXISTS short-circuits on the first match and handles NULLs safer than NOT IN."
                ),
                "key_terms": ["INNER JOIN", "LEFT JOIN", "SELF JOIN", "CTE", "EXISTS"],
                "sample_question": (
                    "Why does filtering a right-table column in WHERE break a LEFT JOIN, and why is NOT "
                    "EXISTS often safer than NOT IN?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 5,
                "title": "Indexes, Views & Query Basics",
                "objective": "Speed up selective reads while balancing write overhead.",
                "micro_lesson": (
                    "Most relational databases implement indexes as B+ Trees: internal nodes route searches "
                    "and linked leaf nodes hold sorted keys for O(log n) point lookups and fast range scans. "
                    "A clustered index defines physical row order (typically the primary key), while a "
                    "covering index includes every requested column for an index-only scan. Composite indexes "
                    "follow the leftmost prefix rule: (a, b, c) accelerates queries on (a), (a, b), and "
                    "(a, b, c), not (b) alone. Every extra index slows writes and uses disk, so verify with "
                    "EXPLAIN ANALYZE before adding indexes. Standard views simplify queries logically."
                ),
                "key_terms": ["B+ Tree", "covering index", "leftmost prefix rule", "EXPLAIN ANALYZE", "clustered index"],
                "sample_question": (
                    "How does a B+ Tree composite index on (a, b, c) follow the leftmost prefix rule, and "
                    "what is the write trade-off of adding indexes?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 6,
                "title": "Transactions, ACID & Concurrency",
                "objective": "Protect multi-step updates from crashes and race conditions.",
                "micro_lesson": (
                    "A transaction groups SQL statements into one logical unit guaranteed by ACID. Atomicity "
                    "ensures all-or-nothing execution via undo logs. Consistency keeps every committed state "
                    "valid against constraints. Isolation separates concurrent transactions via locking or "
                    "MVCC (Multi-Version Concurrency Control). Durability guarantees committed data survives "
                    "crashes through Write-Ahead Logging (WAL) flushed before commit returns. SQL isolation "
                    "levels trade concurrency against anomalies: Read Committed stops dirty reads, Repeatable "
                    "Read also prevents non-repeatable reads, and Serializable prevents phantoms too at higher "
                    "contention cost."
                ),
                "key_terms": ["ACID", "Write-Ahead Logging", "MVCC", "dirty read", "Read Committed"],
                "sample_question": (
                    "Explain how Atomicity and Durability work internally during a crash, and compare Read "
                    "Committed against Serializable isolation."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 7,
                "title": "Capstone Viva — Real-World Database Design & Queries",
                "objective": "Design a reliable, indexed schema and reason about transactional correctness.",
                "micro_lesson": (
                    "Real database interviews combine modeling, SQL, indexing, and concurrency in one prompt—"
                    "for example, designing a ticket booking or wallet transfer system. Begin by sketching "
                    "normalized core tables with clear primary and foreign keys and CHECK constraints (like "
                    "non-negative balance). Identify the hottest read queries to choose minimal composite "
                    "indexes and avoid full sequential scans. Protect critical multi-row state changes inside "
                    "transactions using appropriate isolation or row-level locks (SELECT ... FOR UPDATE) to "
                    "prevent double-booking race conditions. Always validate query plans with EXPLAIN ANALYZE "
                    "under realistic data volume."
                ),
                "key_terms": ["schema design", "SELECT FOR UPDATE", "race condition", "composite index", "sequential scan"],
                "sample_question": (
                    "Design the tables, constraints, key index, and transaction safety strategy for a seat "
                    "booking system so two users cannot book the same seat simultaneously."
                ),
                "is_capstone": True,
            },
        ],
    },
    {
        "course_id": "ai-ml-essentials",
        "title": "AI & Machine Learning Essentials",
        "category": "AI & ML",
        "level": "Beginner–Intermediate",
        "daily_minutes": "20 min/day",
        "summary": (
            "Go from ML problem framing and classical models to evaluation metrics, bias-variance "
            "debugging, and neural/transformer foundations."
        ),
        "learning_outcomes": [
            "Prevent data leakage and split datasets properly for honest evaluation.",
            "Choose between linear models, trees, ensembles, and neural networks.",
            "Interpret precision, recall, F1, RMSE, and R² against business costs.",
            "Diagnose overfitting vs. underfitting and explain transformer attention clearly.",
        ],
        "passing_daily_score": PASSING_DAILY_SCORE,
        "passing_capstone_score": PASSING_CAPSTONE_SCORE,
        "days": [
            {
                "day_number": 1,
                "title": "ML Workflow, Features & Train/Test Splits",
                "objective": "Frame an ML task cleanly and avoid data leakage.",
                "micro_lesson": (
                    "A reliable ML workflow starts with defining the prediction target, baseline heuristic, "
                    "and success metric before fitting any model. Separate data into training, validation, "
                    "and held-out test sets so hyperparameter tuning never contaminates final reporting. "
                    "Data leakage happens when future information or test-set statistics—such as fitting a "
                    "scaler or imputer on the full dataset before splitting—sneak into training, inflating "
                    "offline accuracy that collapses in production. For time-series data, always split "
                    "chronologically instead of randomly shuffling. Good feature engineering and clean labels "
                    "routinely deliver bigger gains than swapping model families."
                ),
                "key_terms": ["data leakage", "validation set", "feature engineering", "baseline", "chronological split"],
                "sample_question": (
                    "What is data leakage, give one preprocessing example that causes it, and explain why "
                    "time-series data needs a chronological split."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 2,
                "title": "Linear & Logistic Regression",
                "objective": "Explain linear models, loss functions, and feature scaling intuitively.",
                "micro_lesson": (
                    "Linear regression predicts continuous outputs as a weighted sum of features plus a bias "
                    "term, typically trained by minimizing Mean Squared Error (MSE) via closed-form normal "
                    "equations or gradient descent. Logistic regression adapts that linear score for binary "
                    "classification by passing it through the sigmoid function to output a probability between "
                    "0 and 1, optimized with binary cross-entropy (log loss). Both models are fast, "
                    "interpretable baselines—and sensitive to feature scales when regularized or trained with "
                    "gradient descent, so standardize numeric features inside the training pipeline. Check "
                    "for multicollinearity and non-linear relationships using residual plots."
                ),
                "key_terms": ["sigmoid", "log loss", "gradient descent", "feature scaling", "MSE"],
                "sample_question": (
                    "Why does logistic regression use a sigmoid and log loss instead of MSE, and when is "
                    "feature scaling necessary?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 3,
                "title": "Decision Trees, Random Forests & k-NN",
                "objective": "Compare non-parametric and ensemble learners on tabular data.",
                "micro_lesson": (
                    "Decision trees partition feature space with axis-aligned splits maximizing purity "
                    "(Gini impurity or entropy). They require minimal scaling and handle non-linear rules, "
                    "but deep unpruned trees memorize noise and overfit easily. Random Forests reduce that "
                    "variance via bagging: training many trees on bootstrapped samples and random feature "
                    "subsets, then averaging predictions. Gradient boosting builds trees sequentially to fix "
                    "prior errors, lowering bias further. By contrast, k-NN performs lazy instance-based "
                    "prediction using distance metrics—so it requires careful scaling and struggles in high "
                    "dimensions (curse of dimensionality) and slow large-scale inference."
                ),
                "key_terms": ["Gini impurity", "bagging", "Random Forest", "k-NN", "curse of dimensionality"],
                "sample_question": (
                    "How does a Random Forest reduce overfitting compared to a single decision tree, and "
                    "why does k-NN struggle with high-dimensional unscaled data?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 4,
                "title": "Evaluation Metrics (Precision, Recall, F1, RMSE, R²)",
                "objective": "Match evaluation metrics to class imbalance and real-world error cost.",
                "micro_lesson": (
                    "Accuracy misleads whenever classes are imbalanced: predicting 'not fraud' for 99% of "
                    "transactions yields 99% accuracy while catching zero fraud. Precision measures how "
                    "many predicted positives are truly positive (penalizing false alarms); recall measures "
                    "how many actual positives were caught (penalizing missed cases). F1 takes their harmonic "
                    "mean when both matter, while PR-AUC tracks imbalanced ranking quality across thresholds. "
                    "For regression, RMSE penalizes large outliers in original units, MAE stays robust to "
                    "outliers, and R² reports the fraction of variance explained relative to predicting the "
                    "mean."
                ),
                "key_terms": ["precision", "recall", "F1 score", "RMSE", "class imbalance"],
                "sample_question": (
                    "For a cancer screening model vs. a spam filter, would you prioritize recall or "
                    "precision—and why can accuracy mislead on imbalanced data?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 5,
                "title": "Overfitting, Bias-Variance & Regularization",
                "objective": "Diagnose generalization errors using learning curves and regularization.",
                "micro_lesson": (
                    "Generalization error balances bias (error from overly simple assumptions, causing "
                    "underfitting) and variance (sensitivity to small training-set fluctuations, causing "
                    "overfitting). High training and validation error signals underfitting—try richer "
                    "features or higher capacity. Low training error with high validation error signals "
                    "overfitting—gather more data, simplify the model, or add regularization. L2 (Ridge) "
                    "shrinks weights smoothly, while L1 (Lasso) drives weak weights to zero for implicit "
                    "feature selection. For neural networks, combine weight decay, dropout, data "
                    "augmentation, and early stopping guided by cross-validation."
                ),
                "key_terms": ["bias-variance trade-off", "overfitting", "L1 Lasso", "L2 Ridge", "early stopping"],
                "sample_question": (
                    "How do you distinguish underfitting from overfitting on a learning curve, and how do "
                    "L1 and L2 regularization differ?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 6,
                "title": "Neural Networks & Transformer Basics",
                "objective": "Explain backpropagation and self-attention clearly without heavy math.",
                "micro_lesson": (
                    "Neural networks stack linear projections and non-linear activations (like ReLU or GELU) "
                    "so layers learn hierarchical representations. Training runs a forward pass, computes "
                    "loss, calculates gradients via backpropagation (chain rule), and updates weights with "
                    "optimizers such as AdamW. Transformers replaced sequential RNN bottlenecks with "
                    "self-attention: each token computes Query, Key, and Value vectors to attend to relevant "
                    "context tokens in parallel across the sequence. Positional encodings restore word order, "
                    "residual connections stabilize deep training, and pre-trained LLMs scale this pattern "
                    "for generation, translation, and reasoning."
                ),
                "key_terms": ["backpropagation", "ReLU", "self-attention", "Query-Key-Value", "positional encoding"],
                "sample_question": (
                    "How does self-attention in a Transformer overcome the sequential limitation of RNNs, "
                    "and why are non-linear activations needed?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 7,
                "title": "Capstone Viva — Framing & Evaluating an ML System",
                "objective": "End-to-end design review of a practical ML feature.",
                "micro_lesson": (
                    "Strong ML interviews evaluate judgment more than memorized formulas. Frame the problem "
                    "first: what decision does the prediction support, what are false-positive vs. "
                    "false-negative costs, and what simple baseline ships first? Define data collection, "
                    "labeling quality, leakage-free splitting, and a fast interpretable model before trying "
                    "complex ensembles or deep learning. Specify offline metrics tied to business impact, "
                    "plus online guardrails such as latency budgets, calibration checks, and drift monitoring "
                    "once live. In this capstone, pitch an end-to-end spam, churn, or triage ML system."
                ),
                "key_terms": ["model drift", "calibration", "offline metric", "latency budget", "baseline model"],
                "sample_question": (
                    "Design an end-to-end ML system to predict customer churn: cover splitting, baseline "
                    "model, metric choice, overfitting control, and post-launch monitoring."
                ),
                "is_capstone": True,
            },
        ],
    },
    {
        "course_id": "dsa-core",
        "title": "Data Structures & Algorithms Core",
        "category": "Computer Science",
        "level": "Intermediate",
        "daily_minutes": "20 min/day",
        "summary": (
            "Sharpen Big-O intuition, linear patterns, hashing, stacks/queues, recursion, and "
            "tree/graph traversals for technical problem-solving rounds."
        ),
        "learning_outcomes": [
            "Analyze time and auxiliary space complexity accurately using Big-O.",
            "Apply two pointers, sliding window, and hash maps to replace O(n²) scans.",
            "Choose stacks, queues, linked lists, trees, or graphs appropriately.",
            "Justify algorithm trade-offs concisely before coding.",
        ],
        "passing_daily_score": PASSING_DAILY_SCORE,
        "passing_capstone_score": PASSING_CAPSTONE_SCORE,
        "days": [
            {
                "day_number": 1,
                "title": "Time & Space Complexity (Big-O)",
                "objective": "Bound algorithm growth accurately and distinguish time from extra space.",
                "micro_lesson": (
                    "Big-O notation characterizes upper-bound asymptotic growth as input size n scales, "
                    "dropping constants and lower-order terms. Recognize the common ladder: O(1) constant, "
                    "O(log n) binary search, O(n) single pass, O(n log n) efficient sorting, O(n²) nested "
                    "pairs, and O(2^n) exhaustive subsets. Always track auxiliary space too—recursion adds "
                    "call-stack frames proportional to maximum depth. Note amortized analysis: appending to "
                    "a dynamic array occasionally resizes in O(n) yet averages O(1) per append. State input "
                    "constraints first in interviews so you target the right complexity tier immediately."
                ),
                "key_terms": ["Big-O", "auxiliary space", "amortized O(1)", "call stack", "O(n log n)"],
                "sample_question": (
                    "What is the difference between worst-case and amortized O(1) complexity, and why does "
                    "recursion consume extra space?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 2,
                "title": "Arrays, Two Pointers & Sliding Window",
                "objective": "Collapse nested array scans into clean linear-time traversals.",
                "micro_lesson": (
                    "Contiguous arrays give O(1) random indexing and great CPU cache locality, while mid-array "
                    "inserts/deletes cost O(n) due to shifting. Two pointers solve sorted-pair sums, "
                    "in-place deduplication, and palindrome checks in O(n) time and O(1) space by moving "
                    "indices monotonically. Sliding window maintains a dynamic subarray or substring with "
                    "expand/shrink rules—perfect for maximum subarray sum of fixed size k or longest "
                    "substring without repeating characters. Because each pointer crosses the array at most "
                    "once, total work stays O(n) despite looking like a nested loop."
                ),
                "key_terms": ["two pointers", "sliding window", "cache locality", "in-place", "monotonic"],
                "sample_question": (
                    "When can you apply a sliding window instead of brute force, and why is its total "
                    "runtime O(n) even with an inner while loop?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 3,
                "title": "Hash Maps & Hash Sets",
                "objective": "Trade O(n) memory for O(1) average lookup and grouping.",
                "micro_lesson": (
                    "Hash tables map immutable keys through a hash function into bucket indices, delivering "
                    "average O(1) insert, lookup, and delete. When collisions happen, engines resolve them "
                    "via chaining (lists/trees in buckets) or open addressing, and resize once load factor "
                    "exceeds a threshold. Hash maps shine for frequency counting, Two Sum complements, "
                    "anagram grouping, and caching memoized results. Hash sets detect duplicates and check "
                    "membership cleanly. In interviews, mention worst-case O(n) collision degradation and "
                    "note that hash tables do not maintain sorted key order for range queries."
                ),
                "key_terms": ["hash collision", "load factor", "chaining", "frequency map", "memoization"],
                "sample_question": (
                    "How do hash maps achieve average O(1) lookup, what happens on collisions, and when "
                    "would you avoid a hash map?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 4,
                "title": "Stacks & Queues",
                "objective": "Model LIFO/FIFO workflows and monotonic interview patterns.",
                "micro_lesson": (
                    "A stack is LIFO (Last-In, First-Out): push and pop happen at the same end, making it "
                    "ideal for balanced parentheses, undo history, expression parsing, and iterative DFS. "
                    "Monotonic stacks solve 'next greater element' and histogram area problems in O(n) by "
                    "maintaining ordered candidates. A queue is FIFO (First-In, First-Out), powering BFS, "
                    "task schedulers, and rate-limit windows. Use a deque (double-ended queue) so both ends "
                    "push/pop in O(1); never pop(0) from a Python list in a tight loop because shifting "
                    "costs O(n) every time."
                ),
                "key_terms": ["LIFO", "FIFO", "monotonic stack", "deque", "pop(0) trap"],
                "sample_question": (
                    "Contrast stacks and queues with one real interview problem each, and explain why "
                    "collections.deque beats a Python list for queues."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 5,
                "title": "Linked Lists & Recursion",
                "objective": "Manipulate node pointers cleanly and reason about base cases.",
                "micro_lesson": (
                    "Linked lists store non-contiguous nodes connected by pointers. Inserting or deleting "
                    "at a known node costs O(1), while random access costs O(n). Dummy head nodes simplify "
                    "edge cases during merges or reversals, and slow/fast pointers (Floyd's algorithm) "
                    "detect cycles and locate midpoints in O(1) space. Recursion expresses self-similar "
                    "subproblems cleanly with two essentials: a terminating base case and progress toward "
                    "it. Watch stack-overflow limits on very deep inputs, and memoize overlapping recursive "
                    "subproblems to avoid exponential recomputation."
                ),
                "key_terms": ["dummy head", "slow and fast pointers", "cycle detection", "base case", "overlapping subproblems"],
                "sample_question": (
                    "How does Floyd's slow/fast pointer technique detect a cycle in O(1) space, and what "
                    "two ingredients prevent infinite recursion?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 6,
                "title": "Trees, BFS/DFS & Graph Basics",
                "objective": "Choose BFS vs. DFS cleanly for hierarchical and cyclic networks.",
                "micro_lesson": (
                    "Binary trees branch into left/right children; Binary Search Trees keep left < node < "
                    "right for O(log n) balanced operations (degrading to O(n) if skewed). Graphs generalize "
                    "trees with arbitrary edges and possible cycles, so always track a visited set during "
                    "traversal. Breadth-First Search (BFS) uses a queue to explore level by level—ideal for "
                    "shortest path in unweighted graphs. Depth-First Search (DFS) uses recursion or a stack "
                    "for backtracking, topological sort, and connected components. Both traverse V vertices "
                    "and E edges in O(V + E) time using adjacency lists."
                ),
                "key_terms": ["BFS", "DFS", "visited set", "adjacency list", "Binary Search Tree"],
                "sample_question": (
                    "When should you pick BFS over DFS, and why is a visited set mandatory on general "
                    "graphs?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 7,
                "title": "Capstone Viva — Choosing the Right Data Structure",
                "objective": "Justify end-to-end data structure decisions under real constraints.",
                "micro_lesson": (
                    "Interviewers care deeply about why you pick a structure before typing code. Clarify "
                    "operations first: mostly point lookups (hash map), sorted range queries (balanced BST "
                    "or sorted array + binary search), shortest unweighted hops (BFS + queue), undo/nesting "
                    "(stack), or top-k streaming elements (min-heap). Combining two structures unlocks "
                    "classic designs—for instance, an LRU cache pairs a hash map (O(1) lookup) with a "
                    "doubly linked list (O(1) eviction/reorder). Walk through time, space, and edge cases "
                    "explicitly."
                ),
                "key_terms": ["LRU cache", "doubly linked list", "min-heap", "trade-off", "constraint analysis"],
                "sample_question": (
                    "Design an LRU cache with O(1) get and put operations—explain which two data "
                    "structures you combine and how eviction works."
                ),
                "is_capstone": True,
            },
        ],
    },
    {
        "course_id": "os-cs-fundamentals",
        "title": "Operating Systems & CS Fundamentals",
        "category": "Computer Science",
        "level": "Intermediate",
        "daily_minutes": "15–20 min/day",
        "summary": (
            "Master processes, threads, scheduling, deadlocks, virtual memory, paging, and core "
            "networking protocols (TCP/UDP, HTTP, DNS)."
        ),
        "learning_outcomes": [
            "Differentiate processes, threads, and context-switch overhead clearly.",
            "Explain deadlocks, Coffman conditions, and practical lock ordering.",
            "Trace virtual-to-physical memory translation using page tables and TLB.",
            "Walk through DNS, TCP 3-way handshake, TLS, and HTTP request lifecycles.",
        ],
        "passing_daily_score": PASSING_DAILY_SCORE,
        "passing_capstone_score": PASSING_CAPSTONE_SCORE,
        "days": [
            {
                "day_number": 1,
                "title": "Processes vs Threads & Context Switching",
                "objective": "Understand memory isolation vs. lightweight thread sharing.",
                "micro_lesson": (
                    "A process is an isolated running program with its own virtual address space, file "
                    "descriptors, heap, and Process Control Block (PCB). A thread is a lightweight execution "
                    "unit inside a process: sibling threads share code, heap, and open files while keeping "
                    "their own stack, program counter, and registers. Because threads share the same address "
                    "space, switching between them avoids flushing the page table and TLB, making thread "
                    "context switches faster than process switches. However, shared memory introduces race "
                    "conditions requiring synchronization primitives like mutexes."
                ),
                "key_terms": ["process", "thread", "context switch", "PCB", "TLB"],
                "sample_question": (
                    "What resources do threads share vs. own privately, and why is switching threads "
                    "cheaper than switching processes?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 2,
                "title": "CPU Scheduling Algorithms",
                "objective": "Compare throughput, latency, fairness, and starvation across schedulers.",
                "micro_lesson": (
                    "CPU schedulers decide which ready process runs next. First-Come First-Served (FCFS) is "
                    "simple but suffers the convoy effect when one long job blocks short ones. Shortest Job "
                    "First (SJF) minimizes average waiting time theoretically but risks starvation and needs "
                    "burst estimates. Round Robin (RR) gives each task a fixed time quantum for responsive "
                    "time-sharing—too small wastes time on context switches, too large acts like FCFS. "
                    "Modern OS schedulers use multi-level feedback queues or priority aging to balance "
                    "interactivity, throughput, and fairness."
                ),
                "key_terms": ["time quantum", "Round Robin", "convoy effect", "starvation", "throughput"],
                "sample_question": (
                    "Compare Round Robin and Shortest Job First, including what happens when the Round "
                    "Robin time quantum is too small or too large."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 3,
                "title": "Deadlocks & Synchronization",
                "objective": "Spot and prevent concurrency stalls with Coffman conditions.",
                "micro_lesson": (
                    "A deadlock occurs when threads wait forever for resources held by each other. All four "
                    "Coffman conditions must hold simultaneously: Mutual Exclusion, Hold and Wait, No "
                    "Preemption, and Circular Wait. Breaking even one breaks the deadlock—for instance, "
                    "enforcing a global lock-acquisition order eliminates Circular Wait in production code. "
                    "Synchronization tools include mutexes (binary ownership lock), semaphores (counting "
                    "permits), and condition variables. Avoid holding locks during slow network I/O to keep "
                    "contention low."
                ),
                "key_terms": ["deadlock", "Coffman conditions", "circular wait", "mutex", "semaphore"],
                "sample_question": (
                    "State the four Coffman conditions for deadlock and describe one practical strategy "
                    "that breaks Circular Wait."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 4,
                "title": "Memory Management & Paging",
                "objective": "Trace how virtual addresses translate cleanly to physical frames.",
                "micro_lesson": (
                    "Paging divides virtual memory into fixed-size pages and physical RAM into equal-sized "
                    "frames, eliminating external fragmentation. The CPU emits a virtual address split into "
                    "a page number and offset; the MMU looks up the frame via a page table and combines it "
                    "with the offset. Because extra RAM lookups per instruction would be slow, CPUs cache "
                    "recent translations in the Translation Lookaside Buffer (TLB). A TLB hit finishes "
                    "quickly, whereas a TLB miss walks the page table. Protection bits inside page entries "
                    "enforce read, write, and execute permissions per process."
                ),
                "key_terms": ["paging", "page table", "TLB", "MMU", "external fragmentation"],
                "sample_question": (
                    "Trace how a virtual address translates to a physical address with paging, and explain "
                    "the role of the TLB."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 5,
                "title": "Virtual Memory, Thrashing & Caching",
                "objective": "Explain demand paging, page faults, and why thrashing kills performance.",
                "micro_lesson": (
                    "Virtual memory lets programs address more space than physical RAM using demand paging: "
                    "pages load from disk only when accessed. Accessing an unmapped page triggers a page "
                    "fault, forcing the OS to fetch it from storage—orders of magnitude slower than RAM. "
                    "When RAM fills, eviction policies like LRU (Least Recently Used) swap out cold pages. "
                    "If active working sets exceed physical RAM, the system enters thrashing: spending more "
                    "time swapping pages than executing code. Scaling RAM or reducing memory footprint fixes "
                    "thrashing faster than tweaking CPU clocks."
                ),
                "key_terms": ["demand paging", "page fault", "thrashing", "LRU", "working set"],
                "sample_question": (
                    "What triggers a page fault, what is thrashing, and how does LRU eviction help keep "
                    "hot pages in RAM?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 6,
                "title": "Computer Networks Basics (HTTP, TCP/UDP, DNS)",
                "objective": "Trace a browser request end to end and pick TCP vs. UDP.",
                "micro_lesson": (
                    "Typing a URL triggers DNS resolution to map a domain name to an IP address, followed "
                    "by TCP's 3-way handshake (SYN, SYN-ACK, ACK), TLS negotiation for HTTPS encryption, and "
                    "an HTTP request/response exchange. TCP is connection-oriented, reliable, and ordered "
                    "with flow and congestion control—ideal for web APIs, file transfers, and databases. "
                    "UDP is connectionless and low-latency with no retransmission guarantee—used for DNS, "
                    "live voice/video calls, and gaming where occasional dropped packets beat stalling "
                    "playback."
                ),
                "key_terms": ["TCP 3-way handshake", "UDP", "DNS", "TLS", "HTTP"],
                "sample_question": (
                    "Contrast TCP and UDP with real use cases, and trace what happens after you enter an "
                    "HTTPS URL in a browser."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 7,
                "title": "Capstone Viva — Debugging Systems Under Load",
                "objective": "Connect OS, memory, concurrency, and network symptoms to root causes.",
                "micro_lesson": (
                    "Production incidents blend every layer of CS fundamentals. High CPU with slow tail "
                    "latency may signal spin-locks, runaway loops, or excessive context switches. Rising "
                    "disk I/O alongside stalled requests points to memory pressure and thrashing. Zero CPU "
                    "with hung workers often indicates a deadlock or exhausted connection pool. Timeouts "
                    "before reaching the app point to DNS, TLS, or TCP handshake bottlenecks. Practice "
                    "structured triage: check symptoms, isolate CPU vs. memory vs. I/O vs. network, form a "
                    "hypothesis, and confirm with metrics before patching."
                ),
                "key_terms": ["tail latency", "contention", "thrashing", "connection pool", "triage"],
                "sample_question": (
                    "A web service suddenly stalls with low CPU but high response latency—how would you "
                    "systematically check for deadlock, thrashing, or network bottlenecks?"
                ),
                "is_capstone": True,
            },
        ],
    },
    {
        "course_id": "genai-rag-agents",
        "title": "Applied GenAI, RAG & Prompt Engineering",
        "category": "AI & ML",
        "level": "Intermediate",
        "daily_minutes": "20 min/day",
        "summary": (
            "Learn practical prompt design, semantic similarity, chunking, grounded RAG, tool-calling "
            "agent loops, and hallucination evaluation for real AI apps."
        ),
        "learning_outcomes": [
            "Design reliable prompts with structured JSON schemas and constraints.",
            "Explain embeddings, cosine similarity, chunking, and hybrid retrieval.",
            "Build safe tool-calling loops with clear error handling and fallbacks.",
            "Evaluate faithfulness, citation grounding, and multilingual UX trade-offs.",
        ],
        "passing_daily_score": PASSING_DAILY_SCORE,
        "passing_capstone_score": PASSING_CAPSTONE_SCORE,
        "days": [
            {
                "day_number": 1,
                "title": "Prompt Engineering & Structured Outputs",
                "objective": "Turn fragile free-form prompts into deterministic, parseable responses.",
                "micro_lesson": (
                    "Reliable LLM applications treat prompts like API contracts. Provide explicit role "
                    "context, unambiguous instructions, concise constraints, and few-shot examples when "
                    "formatting nuance matters. For downstream UI rendering or scoring, request strict JSON "
                    "schemas (e.g., response_format json_object) rather than scraping free-form prose, and "
                    "always validate keys and bounds before use. Tune temperature low for extraction or "
                    "classification and slightly higher for varied tutoring drills. Also plan token budgets "
                    "carefully: reasoning tokens can consume max_tokens and starve final JSON output."
                ),
                "key_terms": ["structured output", "few-shot prompting", "temperature", "token budget", "schema validation"],
                "sample_question": (
                    "How do you make LLM outputs reliable enough for application code, and why can "
                    "reasoning tokens break JSON extraction?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 2,
                "title": "Embeddings & Semantic Similarity",
                "objective": "Understand vector search intuition and lexical vs. dense trade-offs.",
                "micro_lesson": (
                    "Embeddings map text into dense numeric vectors so semantically similar sentences land "
                    "near one another in vector space. Retrieval measures closeness using cosine similarity "
                    "or dot product against indexed document vectors. Remember a critical rule: embed "
                    "documents and queries with the exact same model family so their spaces align. Dense "
                    "embeddings excel at paraphrases and synonyms, while lexical methods like BM25 or "
                    "TF-IDF excel at exact identifiers, error codes, and rare terms. Combining both signals "
                    "(hybrid search) boosts recall on technical documentation."
                ),
                "key_terms": ["embeddings", "cosine similarity", "BM25", "TF-IDF", "hybrid search"],
                "sample_question": (
                    "Why must ingestion and query embeddings use the same model, and when do TF-IDF or "
                    "BM25 outperform dense embeddings?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 3,
                "title": "Chunking & Document Ingestion Pipelines",
                "objective": "Preserve meaning across long PDFs, tables, and scanned notes.",
                "micro_lesson": (
                    "Garbage in means garbage out in retrieval systems. Document ingestion converts PDFs "
                    "or note photos into clean Markdown (preserving headings, lists, and tables), normalizes "
                    "whitespace, and splits long texts into overlapping chunks—typically 300–500 tokens or "
                    "around 1,000 characters with 10–15% overlap so facts crossing boundaries are not cut in "
                    "half. Prefer heading- and paragraph-aware splitting over blind character cuts, attach "
                    "source metadata (filename, section heading), and cache parsed artifacts by SHA-256 hash "
                    "so re-querying unchanged documents wastes zero latency or API credits."
                ),
                "key_terms": ["chunk overlap", "heading-aware chunking", "SHA-256 cache", "metadata", "Markdown parsing"],
                "sample_question": (
                    "Why do chunking pipelines add overlap and preserve headings, and how does SHA-256 "
                    "caching help document-parsing apps?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 4,
                "title": "Retrieval-Augmented Generation (RAG) & Grounding",
                "objective": "Decide when to use RAG vs. fine-tuning and cut hallucinations.",
                "micro_lesson": (
                    "RAG pairs an external knowledge source with an LLM at query time: retrieve top-k "
                    "relevant sections, inject them cleanly into the prompt, and instruct the model to cite "
                    "sources and abstain when context is missing. Choose RAG when facts change frequently, "
                    "citations matter, or per-user access control applies. Choose fine-tuning (or LoRA) to "
                    "adapt tone, format, or specialized reasoning style rather than memorizing mutable facts. "
                    "On very long prompts, rerankers combat the 'lost in the middle' effect by pushing the "
                    "best evidence chunks to the front."
                ),
                "key_terms": ["RAG", "grounding", "fine-tuning", "reranker", "lost in the middle"],
                "sample_question": (
                    "When should you choose RAG over fine-tuning, and what prompt rule helps prevent "
                    "unsupported hallucinations?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 5,
                "title": "Tool Calling & AI Agent Loops",
                "objective": "Orchestrate bounded, observable tool calls safely.",
                "micro_lesson": (
                    "Agent workflows let an LLM decide when to invoke deterministic tools—calculators, "
                    "search APIs, speech scorers, or database lookups—instead of guessing. A safe agent "
                    "loop validates every tool argument against a strict schema, enforces maximum step "
                    "limits and timeouts, treats external/tool output as untrusted data, and returns clear "
                    "fallback behavior when a tool fails. Prefer deterministic routing (such as calibrated "
                    "decision classifiers) whenever workflow branches are finite and auditable, reserving "
                    "open-ended agent autonomy for genuinely ambiguous multi-step tasks."
                ),
                "key_terms": ["tool calling", "deterministic routing", "step limit", "timeout guard", "fallback"],
                "sample_question": (
                    "What safeguards prevent an AI agent loop from getting stuck or executing invalid "
                    "actions, and when is deterministic routing better?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 6,
                "title": "Evaluation, Guardrails & Hallucination Control",
                "objective": "Measure RAG quality systematically rather than eyeballing demos.",
                "micro_lesson": (
                    "Evaluate retrieval-augmented pipelines with the RAG triad: Context Precision/Recall "
                    "(did we fetch the right chunks?), Faithfulness (is every claim supported by those "
                    "chunks?), and Answer Relevance (did we answer the user's question?). Pair automated "
                    "rubric checks with human spot-checks—especially for multilingual Indian-language apps "
                    "where tone and code-mixing matter. Add guardrails against prompt injection in uploaded "
                    "documents, never embed server secrets in browser HTML when avoidable, and log whether "
                    "answers came from live models or fallback rules for transparent auditing."
                ),
                "key_terms": ["faithfulness", "context recall", "answer relevance", "prompt injection", "guardrail"],
                "sample_question": (
                    "Explain the RAG triad metrics and describe how you would defend against prompt "
                    "injection hidden inside an uploaded PDF."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 7,
                "title": "Capstone Viva — Designing a Multilingual AI Tutor/Agent",
                "objective": "Architect an end-to-end grounded voice tutor with honest trade-offs.",
                "micro_lesson": (
                    "Design a multilingual AI study mentor supporting Indian languages: start with "
                    "document ingestion (PDF/handwritten photo → Markdown + cache), choose full-context vs. "
                    "chunking cleanly based on length, generate adaptive drills in native script while "
                    "keeping English tech terms intact, capture code-mixed speech accurately, evaluate "
                    "answers with a calibrated decision layer, and synthesize natural mentor audio with safe "
                    "fallbacks. Explain latency trade-offs, secret hygiene, consent for voice cloning, and "
                    "how you measure whether learners actually improve across sessions."
                ),
                "key_terms": ["code-mixing", "latency trade-off", "consent gate", "fallback chain", "evaluation loop"],
                "sample_question": (
                    "Walk through the architecture, failure fallbacks, and evaluation strategy for a "
                    "multilingual voice AI tutor built for Indian learners."
                ),
                "is_capstone": True,
            },
        ],
    },
    {
        "course_id": "tech-communication",
        "title": "Technical Communication & Interview Readiness",
        "category": "Career & Soft Skills",
        "level": "All Levels",
        "daily_minutes": "15 min/day",
        "summary": (
            "Practice crisp self-introductions, project storytelling, STAR answers, plain-language "
            "explanations, and calm handling of tough follow-ups."
        ),
        "learning_outcomes": [
            "Deliver a focused 60-second introduction tailored to the target role.",
            "Present technical projects around problem, architecture, trade-offs, and impact.",
            "Answer behavioral questions crisply using the STAR framework.",
            "Recover gracefully when stuck and ask sharp clarifying questions.",
        ],
        "passing_daily_score": PASSING_DAILY_SCORE,
        "passing_capstone_score": PASSING_CAPSTONE_SCORE,
        "days": [
            {
                "day_number": 1,
                "title": "Crisp 60-Second Self-Introduction",
                "objective": "Hook an interviewer in under a minute without reciting a resume.",
                "micro_lesson": (
                    "A strong 'Tell me about yourself' answer follows Present–Past–Future in 45–60 seconds. "
                    "Open with who you are right now and your core technical focus. Briefly highlight one "
                    "or two concrete proofs from the past—a shipped project, internship, or hackathon "
                    "result with measurable outcomes. Close with why you are excited about this specific "
                    "role and what problem you want to help solve next. Skip long childhood stories or "
                    "reading every bullet from your resume. Speak calmly, pause between sections, and end "
                    "with a natural handoff so the interviewer can dive straight into your strongest topic."
                ),
                "key_terms": ["Present-Past-Future", "concrete proof", "pacing", "elevator pitch", "role alignment"],
                "sample_question": (
                    "Give a crisp 60-second introduction tailored for a junior AI/software engineering "
                    "role using Present–Past–Future."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 2,
                "title": "Explaining a Technical Project Clearly",
                "objective": "Communicate architecture decisions, trade-offs, and real outcomes.",
                "micro_lesson": (
                    "Interviewers hear dozens of project summaries—make yours memorable with Problem, "
                    "Approach, Hardest Challenge, and Result. State the real user problem in one sentence, "
                    "outline the 3–4 core components at a high level, name one concrete bug or trade-off "
                    "you personally solved (not just 'we used X'), and close with honest evidence: test "
                    "coverage, latency, users, or limitations. Avoid dumping a list of ten library names "
                    "without explaining why you chose them. Tailor depth dynamically—offer the 30-second "
                    "headline first, then invite follow-ups on the part that interests them."
                ),
                "key_terms": ["trade-off", "ownership", "architecture summary", "measurable outcome", "headline-first"],
                "sample_question": (
                    "Explain one technical project you built: what problem it solved, one difficult "
                    "bug or trade-off you handled, and an honest limitation."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 3,
                "title": "STAR Method for Behavioral Questions",
                "objective": "Structure teamwork, conflict, and failure stories with clear takeaways.",
                "micro_lesson": (
                    "STAR stands for Situation, Task, Action, and Result. Keep Situation and Task brief "
                    "(about 20% of your answer) so most of your time highlights Action—the exact decisions "
                    "and steps *you* took, using 'I' rather than vague 'we.' Close with the concrete Result "
                    "plus one sentence on what you learned or changed afterward. Prepare four reusable "
                    "stories covering a tight deadline, a disagreement solved constructively, a mistake you "
                    "owned early, and a time you learned an unfamiliar skill fast. Specific numbers and "
                    "calm accountability immediately build interviewer trust."
                ),
                "key_terms": ["STAR method", "ownership", "accountability", "specific action", "takeaway"],
                "sample_question": (
                    "Tell me about a time a project broke close to a deadline or you disagreed with a "
                    "teammate—answer using STAR."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 4,
                "title": "Breaking Down Complex Concepts Simply",
                "objective": "Explain technical ideas accurately to non-specialists and peers alike.",
                "micro_lesson": (
                    "Clarity beats jargon every time. Start with a one-sentence plain-language definition, "
                    "pair it with one accurate everyday analogy, and then anchor it back to the real "
                    "technical mechanism and boundary condition (where the analogy stops holding). Check "
                    "for understanding before layering deeper formulas. For example, explain caching as "
                    "keeping frequently opened notebooks on your desk instead of walking to the library "
                    "shelf every minute—then note staleness and eviction policies. Being able to flex "
                    "between executive summary and deep engineering detail signals senior-ready thinking."
                ),
                "key_terms": ["plain language", "analogy", "boundary condition", "layered depth", "clarity check"],
                "sample_question": (
                    "Explain either an API, database index, or RAG system in two layers: first for a "
                    "non-technical manager, then with one key engineering detail."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 5,
                "title": "Handling 'I Don't Know' & Follow-Up Probes",
                "objective": "Stay composed under uncertainty instead of bluffing.",
                "micro_lesson": (
                    "Bluffing destroys credibility far faster than admitting a gap. When you genuinely do "
                    "not know an answer, pause briefly, state clearly what you do know versus what you are "
                    "unsure about, and reason from first principles out loud. Say: 'I haven't used that "
                    "exact feature in production, but here is how I would investigate or approximate it...' "
                    "When given a hint or follow-up correction, thank the interviewer, incorporate the new "
                    "constraint calmly, and refine your answer—coachability is one of the strongest signals "
                    "hiring committees look for."
                ),
                "key_terms": ["first principles", "coachability", "no bluffing", "structured pause", "follow-up probe"],
                "sample_question": (
                    "How should you respond when an interviewer asks about a tool or concept you have "
                    "never used before?"
                ),
                "is_capstone": False,
            },
            {
                "day_number": 6,
                "title": "Asking Strong Questions & Clarity Checks",
                "objective": "Turn one-sided Q&A into a thoughtful two-way engineering conversation.",
                "micro_lesson": (
                    "Great interviews feel like collaborating with a future teammate. Before solving an "
                    "ambiguous prompt, ask concise clarifying questions on users, scale, inputs, and "
                    "non-goals—never burn ten minutes solving the wrong problem. At the end, ask specific "
                    "questions that reveal engineering culture, not answers easily googled: how the team "
                    "reviews code and measures success in the first 90 days, what technical bottleneck "
                    "slows delivery today, or how feedback loops work with users. Summarize key points "
                    "briefly to confirm alignment before wrapping up."
                ),
                "key_terms": ["clarifying questions", "non-goals", "90-day success", "engineering culture", "active listening"],
                "sample_question": (
                    "Give two clarifying questions you would ask before solving an open-ended design "
                    "prompt and two thoughtful questions to ask the interviewer at the end."
                ),
                "is_capstone": False,
            },
            {
                "day_number": 7,
                "title": "Capstone Viva — Full Mock Interview Walkthrough",
                "objective": "Combine intro, project story, honesty, and clarity into one cohesive pitch.",
                "micro_lesson": (
                    "Treat this capstone like the opening five minutes of a real technical interview. "
                    "Keep your voice steady, avoid filler loops, lead with the headline answer before "
                    "adding detail, and tie claims to concrete evidence you built or verified. Practice "
                    "blending a crisp self-introduction, a grounded project trade-off, one STAR learning "
                    "moment, and honest disclosure of what you are still improving. When finished, note "
                    "one strength to keep and one habit to tighten next week—continuous spoken iteration "
                    "is what converts knowledge into confident interview performance."
                ),
                "key_terms": ["headline-first", "filler control", "evidence-backed", "self-reflection", "executive presence"],
                "sample_question": (
                    "Run a mini mock-interview pitch: introduce yourself briefly, explain one project "
                    "trade-off you made, and share one area you are actively improving."
                ),
                "is_capstone": True,
            },
        ],
    },
]

_COURSES_BY_ID: dict[str, dict[str, Any]] = {c["course_id"]: c for c in COURSES}


def list_courses(category: str | None = None, level: str | None = None) -> list[dict[str, Any]]:
    """Return deep copies of courses, optionally filtered by category and/or level."""
    out: list[dict[str, Any]] = []
    for course in COURSES:
        if category and category != "All" and course["category"] != category:
            continue
        if level and level != "All" and course["level"] != level:
            continue
        out.append(deepcopy(course))
    return out


def list_categories() -> list[str]:
    """Return sorted unique course categories."""
    return sorted({c["category"] for c in COURSES})


def list_levels() -> list[str]:
    """Return unique course levels in catalog order."""
    seen: list[str] = []
    for c in COURSES:
        if c["level"] not in seen:
            seen.append(c["level"])
    return seen


def get_course(course_id: str) -> dict[str, Any]:
    """Return a course dict by ID or raise KeyError."""
    if course_id not in _COURSES_BY_ID:
        raise KeyError(f"Unknown course_id '{course_id}'.")
    return deepcopy(_COURSES_BY_ID[course_id])


def get_day(course_id: str, day_number: int) -> dict[str, Any]:
    """Return a specific day dict (1..7) for a course or raise KeyError/ValueError."""
    course = _COURSES_BY_ID.get(course_id)
    if course is None:
        raise KeyError(f"Unknown course_id '{course_id}'.")
    for day in course["days"]:
        if int(day["day_number"]) == int(day_number):
            return deepcopy(day)
    raise ValueError(f"Invalid day_number {day_number} for course '{course_id}' (expected 1..7).")


def build_day_notes_markdown(course_id: str, day_number: int) -> str:
    """Format a course day's micro-lesson as clean Markdown for Sarvam 105B / Translate."""
    course = get_course(course_id)
    day = get_day(course_id, day_number)
    terms = ", ".join(day["key_terms"])
    cap_tag = " (Capstone)" if day["is_capstone"] else ""
    return (
        f"# {course['title']} — Day {day['day_number']}: {day['title']}{cap_tag}\n\n"
        f"**Objective:** {day['objective']}\n\n"
        f"## Micro-Lesson\n{day['micro_lesson']}\n\n"
        f"**Key Technical Terms:** {terms}\n"
    )
