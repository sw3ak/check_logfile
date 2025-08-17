import argparse
import json
import re
from prettytable import PrettyTable


class LogAnalyzer:

    def __init__(self):
        self.endpoints = {}
        self.report_types = ['average', 'user-agent', 'status']
        self.date_pattern = re.compile(r'^\d{4}-(0[1-9]|1[012])-(0[1-9]|[12][0-9]|3[01])$')

    def validate_report_type(self, value):
        if value not in self.report_types:
            raise ValueError(f"Error for report type")
        return value

    def validate_date(self, value):
        if value is None:
            return None

        if not self.date_pattern.match(value):
            raise ValueError("Error for date type")

        try:
            year, month, day = map(int, value.split('-'))
            leap_year = (year % 400 == 0) or (year % 100 != 0 and year % 4 == 0)
            if ((month > 12) or (day > 31) or
                    (month == 2 and ((not leap_year and day > 28) or (leap_year and day > 29)))  or
                    (month in [4, 6, 9, 11] and day > 30)):
                raise ValueError
        except ValueError:
            raise ValueError("Error")

        return value

    def read_logfile(self, file_path, date_filter=None):
        with open(file_path, 'r') as file:
            for line in file:
                self.parsing_logline(line, date_filter)

    def parsing_logline(self, line, date_filter):
        try:
            record = json.loads(line.strip())

            if date_filter:
                timestamp = record.get("@timestamp", "")
                if not timestamp.startswith(date_filter):
                    return

            endpoint = record.get("url", "")
            if not endpoint:
                return

            if endpoint not in self.endpoints:
                self.endpoints[endpoint] = {
                    'count': 0,
                    'response_times': [],
                    'user_agents': set(),
                    'statuses': set()
                }

            self.update_stats(endpoint, record)
        except json.JSONDecodeError:
            pass

    def update_stats(self, endpoint, record):
        stats = self.endpoints[endpoint]
        stats['count'] += 1

        if 'response_time' in record:
            stats['response_times'].append(float(record['response_time']))

        if 'http_user_agent' in record and record['http_user_agent']:
            stats['user_agents'].add(record['http_user_agent'])

        if 'status' in record and record['status']:
            stats['statuses'].add(str(record['status']))


class ReportBuilder:
    def __init__(self):
        pass

    @staticmethod
    def get_value(stats, report_type):
        if report_type == 'average':
            times = stats['response_times']
            avg = sum(times) / len(times) if times else 0
            return f"{avg:.3f}s"
        elif report_type == 'user-agent':
            return ', '.join(stats['user_agents'])
        elif report_type == 'status':
            return ', '.join(sorted(stats['statuses']))
        return ''

    def build(self, endpoints_data, report_type):
        table = PrettyTable()
        table.field_names = ["#", "Endpoint", "Requests", report_type.capitalize()]

        sorted_endpoints = sorted(
            endpoints_data.items(),
            key=lambda item: item[1]['count'],
            reverse=True
        )

        for index, (endpoint, stats) in enumerate(sorted_endpoints, start=1):
            table.add_row([
                index,
                endpoint,
                stats['count'],
                self.get_value(stats, report_type)
            ])

        return table


def main():
    parser = argparse.ArgumentParser()
    analyzer = LogAnalyzer()

    parser.add_argument('--file', required=True)
    parser.add_argument('--report', required=True, type=analyzer.validate_report_type)
    parser.add_argument('--date', type=analyzer.validate_date)
    args = parser.parse_args()

    for file_path in args.file.split(','):
        analyzer.read_logfile(file_path.strip(), args.date)

    report_builder = ReportBuilder()
    report = report_builder.build(analyzer.endpoints, args.report)
    print(report)


if __name__ == "__main__":
    main()