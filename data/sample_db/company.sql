-- Sample database used by the read-only SQL sandbox (MCP server).
-- The SQL sandbox MCP server builds company.db from this file automatically on first start.
CREATE TABLE departments (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    location TEXT NOT NULL
);
CREATE TABLE employees (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    department_id INTEGER REFERENCES departments(id),
    manager_id INTEGER REFERENCES employees(id),
    salary INTEGER NOT NULL,
    hire_date TEXT NOT NULL
);
CREATE TABLE projects (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    department_id INTEGER REFERENCES departments(id),
    budget INTEGER NOT NULL
);
CREATE TABLE employee_projects (
    employee_id INTEGER REFERENCES employees(id),
    project_id INTEGER REFERENCES projects(id),
    role TEXT NOT NULL,
    PRIMARY KEY (employee_id, project_id)
);
CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT NOT NULL
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER REFERENCES customers(id),
    order_date TEXT NOT NULL,
    amount INTEGER NOT NULL
);

INSERT INTO departments VALUES
 (1, 'Engineering', 'Lahore'), (2, 'Data', 'Lahore'), (3, 'Sales', 'Karachi'), (4, 'HR', 'Islamabad'), (5, 'Research', 'Lahore');

INSERT INTO employees VALUES
 (1, 'Ayesha Khan',  'ayesha@example.com',  1, NULL, 450000, '2019-03-01'),
 (2, 'Bilal Ahmed',  'bilal@example.com',   1, 1,    260000, '2021-06-15'),
 (3, 'Sara Malik',   'sara@example.com',    1, 1,    240000, '2022-01-10'),
 (4, 'Usman Tariq',  'usman@example.com',   1, 2,    150000, '2023-07-01'),
 (5, 'Hina Raza',    'hina@example.com',    2, 1,    300000, '2020-09-20'),
 (6, 'Omar Farooq',  'omar@example.com',    2, 5,    210000, '2022-11-05'),
 (7, 'Zainab Ali',   'zainab@example.com',  2, 5,    310000, '2021-02-18'),
 (8, 'Hamza Sheikh', 'hamza@example.com',   3, NULL, 280000, '2018-05-30'),
 (9, 'Mariam Noor',  'mariam@example.com',  3, 8,    160000, '2023-03-12'),
 (10,'Ali Hassan',   'ali@example.com',     3, 8,    160000, '2022-08-25'),
 (11,'Fatima Javed', 'fatima@example.com',  4, NULL, 200000, '2020-01-07'),
 (12,'Danish Iqbal', 'danish@example.com',  NULL, 11, 120000, '2024-02-01');

INSERT INTO projects VALUES
 (1, 'Payments API', 1, 5000000), (2, 'Mobile App', 1, 3500000), (3, 'Churn Model', 2, 2000000),
 (4, 'CRM Rollout', 3, 1500000), (5, 'Hiring Portal', 4, 800000);

INSERT INTO employee_projects VALUES
 (2, 1, 'Backend'), (3, 1, 'Backend'), (4, 2, 'Frontend'), (3, 2, 'Backend'),
 (6, 3, 'Analyst'), (7, 3, 'ML Engineer'), (9, 4, 'Sales Lead'), (11, 5, 'Owner');

INSERT INTO customers VALUES
 (1, 'Nadia Traders', 'Lahore'), (2, 'Kamran Stores', 'Karachi'), (3, 'Rehman Pharma', 'Lahore'),
 (4, 'Saba Textiles', 'Faisalabad'), (5, 'Iqra Books', 'Islamabad');

INSERT INTO orders VALUES
 (1, 1, '2026-01-05', 12000), (2, 1, '2026-02-11', 8000), (3, 2, '2026-01-20', 25000),
 (4, 3, '2026-03-02', 4000), (5, 3, '2026-03-15', 6000), (6, 3, '2026-04-01', 9000), (7, 2, '2026-04-18', 15000);
