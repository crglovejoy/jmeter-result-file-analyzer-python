import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from jmeter_html_result_parser import (
    TransactionStatistics,
    main,
    process_file,
)
from pass_fail_criteria import PassFailCriteria


class TestJMeterHtmlResultParser(unittest.TestCase):
    @staticmethod
    def create_statistics():
        return {
            "transaction": "Search",
            "sampleCount": 2,
            "errorCount": 0,
            "errorPct": 0.0,
            "meanResTime": 12.5,
            "medianResTime": 11.0,
            "minResTime": 5.0,
            "maxResTime": 20.0,
            "pct1ResTime": 18.0,
            "pct2ResTime": 19.0,
            "pct3ResTime": 20.0,
            "throughput": 1.5,
            "receivedKBytesPerSec": 2.0,
            "sentKBytesPerSec": 1.0,
        }

    def tearDown(self):
        PassFailCriteria.set_valid_metric_list([])

    def test_process_file_deserializes_transaction_statistics(self):
        statistics = self.create_statistics()
        with tempfile.TemporaryDirectory() as directory:
            stats_path = Path(directory) / "stats.json"
            stats_path.write_text(
                json.dumps({"Search": statistics}), encoding="utf-8"
            )

            parsed_statistics = process_file(stats_path)

        self.assertEqual(
            parsed_statistics,
            {"Search": TransactionStatistics(**statistics)},
        )

    def test_main_reports_unused_criteria_as_a_failure(self):
        statistics = self.create_statistics()
        criteria = {
            "pass_fail_criteria_list": [
                {
                    "label": "Search",
                    "metric": "sampleCount",
                    "operator": ">",
                    "threshold_value": 1.0,
                },
                {
                    "label": "Missing",
                    "metric": "sampleCount",
                    "operator": ">",
                    "threshold_value": 1.0,
                },
            ]
        }

        with tempfile.TemporaryDirectory() as directory:
            working_directory = Path(directory)
            (working_directory / "stats.json").write_text(
                json.dumps({"Search": statistics}), encoding="utf-8"
            )
            (working_directory / "config.toml").write_text(
                'jmeter_stats_file = "stats.json"\n'
                f"pass_fail_criteria_json = '{json.dumps(criteria)}'\n",
                encoding="utf-8",
            )
            output = StringIO()
            with patch(
                "jmeter_html_result_parser.Path.cwd",
                return_value=working_directory,
            ), redirect_stdout(output):
                with self.assertRaises(SystemExit) as exit_context:
                    main("config.toml")

        self.assertEqual(exit_context.exception.code, 1)
        self.assertIn(
            "Criteria label=Missing : metric=sampleCount : operator=>  : "
            "threshold_value=1.00 was not used",
            output.getvalue(),
        )
        self.assertIn(
            "label=Search : metric=sampleCount : 2.00 > 1.00 was TRUE",
            output.getvalue(),
        )


if __name__ == "__main__":
    unittest.main()
