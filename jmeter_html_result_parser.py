import argparse
import os
import sys
import traceback
import tomllib

from dataclasses import dataclass
from pass_fail_criteria import PassFailCriteria, PassFailCriteriaCollection, get_pass_fail_criteria_collection_from_json
from pathlib import Path
from typing import Final

from dataclasses import dataclass
import json
from pathlib import Path

#################
##  Constants  ##
#################

METRICS_LIST: Final[list[str]] = ["transaction", "sampleCount", "errorCount", "errorPct", "meanResTime", "medianResTime",
        "minResTime", "maxResTime", "pct1ResTime", "pct2ResTime", "pct3ResTime", "throughput", 
        "receivedKBytesPerSec", "sentKBytesPerSec"]

@dataclass
class TransactionStatistics:        #HTML REPORT FIELD
    transaction: str                #Label
    sampleCount: int                ##Samples
    errorCount: int                 #FAIL
    errorPct: float                 #Error %
    meanResTime: float              #Average
    medianResTime: float            #Median
    minResTime: float               #Min
    maxResTime: float               #Max
    pct1ResTime: float              #90th %
    pct2ResTime: float              #95th %
    pct3ResTime: float              #99th %
    throughput: float               #Transactions/sec
    receivedKBytesPerSec: float     #Received
    sentKBytesPerSec: float         #Sent




#############################
##  Input File Processing  ##
#############################


def process_file(file_path: str | os.PathLike[str]) -> dict[str, TransactionStatistics]:
    with file_path.open(encoding="utf-8") as file:
        data = json.load(file)

    return {
        name: TransactionStatistics(**values)
        for name, values in data.items()
    }

    return statistics


############
##  Main  ##
############

def main(config_file: str | os.PathLike[str] = "config.toml") -> None:
    try:
        working_directory = Path.cwd()
        with open(working_directory / config_file, "rb") as f:
            config = tomllib.load(f)
        PassFailCriteria.set_valid_metric_list(METRICS_LIST)
        pass_fail_criteria_coll = get_pass_fail_criteria_collection_from_json(config["pass_fail_criteria_json"])
        threshold_fail_msg_list: list[str] = []
        threshold_pass_msg_list: list[str] = []

        html_file_stats: str = config["jmeter_stats_file"].strip()
        stats_dict: dict[str, TransactionStatistics] = process_file(
            working_directory / html_file_stats,
        )

        for key in stats_dict.keys():
            stats = stats_dict.get(key)
            if stats:
                # iterate through the variables defined in the TransactionStatistics class
                for name, value in vars(stats).items():
                    if not name.startswith("__") and not callable(value) and name != "transaction":
                        found, passed, fail_str, pass_str = pass_fail_criteria_coll.find_and_execute_pass_fail_criteria_and_return_success(
                            key,
                            name,
                            value
                        )

                        if found:
                            if passed:
                                if pass_str:
                                    threshold_pass_msg_list.append(pass_str)
                            elif fail_str:
                                    threshold_fail_msg_list.append(fail_str)

        threshold_fail_msg_list.extend(pass_fail_criteria_coll.find_unused_criteria_and_return_fail_str_list())

        if len(threshold_pass_msg_list) > 0:
            print("\nTHRESHOLD ANALYSIS FOUND TEST PASSES")
            for msg in threshold_pass_msg_list:
                print(msg.replace("\n", ""))
        if len(threshold_fail_msg_list) > 0:
            print("\nTHRESHOLD ANALYSIS FOUND TEST FAILURES")
            for msg in threshold_fail_msg_list:
                print(msg.replace("\n",""))
            sys.exit(1)

        sys.exit(0)
    except Exception as error:
        print("Exception occurred:", error)
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "config_file",
        nargs="?",
        default="jmeter_html_parser_config.toml",
        help="TOML configuration file (default: jmeter_html_parser_config.toml)"
    )
    main(parser.parse_args().config_file)
