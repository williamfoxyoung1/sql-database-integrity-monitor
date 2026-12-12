# SQL Database Integrity Monitor

A Python-based SQL Server integrity monitor that uses SHA-256 hashing and a saved baseline to detect added, deleted, or modified records and column schema changes.

![Illustrative database integrity monitoring console output](images/integrity-monitor-demo.png)

*Illustrative output from a simulated monitoring session.*

## Prerequisites

- [SQL Server Developer Edition](https://www.microsoft.com/en-us/sql-server/sql-server-downloads)
- [SQL Server Management Studio (SSMS)](https://learn.microsoft.com/en-us/ssms/install/install)
- [Python 3](https://www.python.org/downloads/)
- [Microsoft ODBC Driver 18 for SQL Server](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server)

Install the Python dependency from the repository directory:

```powershell
python -m pip install -r requirements.txt
```

## How to Use

### 1. Set up the database

Execute `setup.sql` in SSMS. It creates `LibraryDB` and a `Books` table with five sample records if the table does not exist. An existing table is left unchanged.

### 2. Configure the connection

Edit these settings in `database_integrity_monitor.py` if necessary:

```python
SERVER = 'localhost'
DATABASE = 'LibraryDB'
CHECK_INTERVAL = 5
```

For a named instance, use `SERVER = r'localhost\SQLEXPRESS'`. The script uses Windows authentication; your account needs read access to the table and its metadata. The local lab connection trusts the server certificate; use a validated certificate in production.

### 3. Create a baseline

```powershell
python database_integrity_monitor.py
```

```text
A) Create new database baseline
B) Begin database integrity monitoring
C) Exit

Select an option: A
[+] Database baseline created.
[+] Records: 5
[+] Saved to: baseline.json
```

### 4. Monitor the database

Run the program again and select **B**.

```text
[+] Database baseline loaded.
[+] Database: LibraryDB
[+] Check interval: 5 seconds
[*] Monitoring database integrity...
[*] Press CTRL+C to stop.

[OK] Database matches baseline.
```

### 5. Test change detection

While monitoring, run these queries individually in SSMS against the sample database, allowing at least one polling interval between tests.

**Modify a record:**

```sql
UPDATE LibraryDB.dbo.Books SET PublicationYear = 2000 WHERE BookID = 2;
```

```text
[ALERT] Record modified | BookID: 2 | Title: The Hobbit
```

**Delete a record:**

```sql
DELETE FROM LibraryDB.dbo.Books WHERE BookID = 2;
```

```text
[ALERT] Record deleted | BookID: 2 | Title: The Hobbit
```

**Add a record:**

```sql
INSERT INTO LibraryDB.dbo.Books (Title, Author, PublicationYear)
VALUES (N'Animal Farm', N'George Orwell', 1945);
```

```text
[ALERT] Record added | BookID: 6 | Title: Animal Farm
```

**Change the schema:**

```sql
ALTER TABLE LibraryDB.dbo.Books ADD Genre NVARCHAR(100);
```

```text
[ALERT] Database schema has been modified.
```

The examples assume a fresh five-record database. Outstanding alerts may be repeated when the mismatch set changes; adding a column also changes record hashes. Logs are saved to `integrity.log`. Stop monitoring with Ctrl+C. Only recreate the baseline after reviewing and approving the changes.

## Project Files

| File | Purpose |
|---|---|
| `setup.sql` | Creates the sample database |
| `database_integrity_monitor.py` | Creates baselines and monitors changes |
| `requirements.txt` | Python dependency |
| `baseline.json` | Generated baseline |
| `integrity.log` | Generated activity log |

## Limitations

Local learning lab; example outputs are illustrative. The monitor polls one table and detects differences, not whether changes are authorized. Protect the baseline and logs. It does not replace SQL Server auditing or DBCC CHECKDB, and changes between polls may be missed. Live SQL Server testing is not yet verified.
