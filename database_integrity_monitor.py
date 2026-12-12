import hashlib
import json
import logging
import time
from pathlib import Path

import pyodbc

SERVER = 'localhost'
DATABASE = 'LibraryDB'
CHECK_INTERVAL = 5
BASELINE_FILE = Path(__file__).with_name('baseline.json')
LOG_FILE = Path(__file__).with_name('integrity.log')

logging.basicConfig(filename=LOG_FILE, level=logging.INFO,
                    format='%(asctime)s | %(levelname)s | %(message)s')


def calculate_hash(record):
    data = json.dumps(record, sort_keys=True, default=str)
    return hashlib.sha256(data.encode('utf-8')).hexdigest()


def get_database_snapshot():
    connection = pyodbc.connect(
        'DRIVER={ODBC Driver 18 for SQL Server};'
        f'SERVER={SERVER};DATABASE={DATABASE};'
        'Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;',
        timeout=5)
    try:
        cursor = connection.cursor()
        cursor.execute('''SELECT COLUMN_NAME, DATA_TYPE,
            CHARACTER_MAXIMUM_LENGTH, IS_NULLABLE, ORDINAL_POSITION,
            NUMERIC_PRECISION, NUMERIC_SCALE
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = 'dbo' AND TABLE_NAME = 'Books'
            ORDER BY ORDINAL_POSITION''')
        schema = [list(row) for row in cursor.fetchall()]
        if not schema:
            raise RuntimeError('Books table is missing or inaccessible.')
        cursor.execute('SELECT * FROM dbo.Books ORDER BY BookID')
        columns = [column[0] for column in cursor.description]
        records = {}
        for row in cursor.fetchall():
            record = dict(zip(columns, row))
            records[str(record['BookID'])] = {
                'title': record.get('Title'), 'hash': calculate_hash(record)}
        return {'schema': schema, 'records': records}
    finally:
        connection.close()


def create_baseline():
    if BASELINE_FILE.exists():
        if input('Overwrite existing baseline? (Y/N): ').upper() != 'Y':
            print('[*] Baseline creation cancelled.')
            return
    snapshot = get_database_snapshot()
    temporary = BASELINE_FILE.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(snapshot, indent=4, default=str), encoding='utf-8')
    temporary.replace(BASELINE_FILE)
    print('[+] Database baseline created.')
    print(f"[+] Records: {len(snapshot['records'])}")
    print('[+] Saved to: baseline.json')
    logging.info('New database baseline created.')


def compare_database(baseline, current):
    alerts = []
    old, new = baseline['records'], current['records']
    if baseline['schema'] != current['schema']:
        alerts.append('Database schema has been modified.')
    for key in old:
        if key not in new:
            alerts.append(f"Record deleted | BookID: {key} | Title: {old[key]['title']}")
    for key in new:
        if key not in old:
            alerts.append(f"Record added | BookID: {key} | Title: {new[key]['title']}")
        elif old[key]['hash'] != new[key]['hash']:
            alerts.append(f"Record modified | BookID: {key} | Title: {new[key]['title']}")
    return alerts


def monitor_database():
    if not BASELINE_FILE.exists():
        print('[!] No baseline found. Create a baseline first.')
        return
    baseline = json.loads(BASELINE_FILE.read_text(encoding='utf-8'))
    print('[+] Database baseline loaded.')
    print(f'[+] Database: {DATABASE}')
    print(f'[+] Check interval: {CHECK_INTERVAL} seconds')
    print('[*] Monitoring database integrity...')
    print('[*] Press CTRL+C to stop.\n')
    previous = None
    try:
        while True:
            try:
                alerts = compare_database(baseline, get_database_snapshot())
                if alerts != previous:
                    if alerts:
                        for alert in alerts:
                            print(f'[ALERT] {alert}')
                            logging.warning(alert)
                    else:
                        print('[OK] Database matches baseline.')
                        logging.info('Database matches baseline.')
                    previous = alerts
            except (pyodbc.Error, RuntimeError, KeyError) as error:
                print(f'[ERROR] {error}')
                logging.error(str(error))
                previous = None
            time.sleep(CHECK_INTERVAL)
    except KeyboardInterrupt:
        print('\n[*] Monitoring stopped.')


def main():
    print('=' * 45)
    print('       SQL Database Integrity Monitor')
    print('=' * 45)
    print('\nA) Create new database baseline')
    print('B) Begin database integrity monitoring')
    print('C) Exit')
    choice = input('\nSelect an option: ').strip().upper()
    try:
        if choice == 'A':
            create_baseline()
        elif choice == 'B':
            monitor_database()
        elif choice == 'C':
            print('[*] Exiting program.')
        else:
            print('[!] Invalid option.')
    except (pyodbc.Error, OSError, ValueError, RuntimeError, KeyError) as error:
        print(f'[ERROR] {error}')
        logging.error(str(error))


if __name__ == '__main__':
    main()
