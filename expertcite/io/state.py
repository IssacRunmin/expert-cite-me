# -*- coding: utf-8 -*-
"""state.py
utitlity functions for state management

"""
import os
import json
import pandas as pd

def load_state(out_csv:str, state_file:str, default_columns:list) -> dict:
    do_load = True
    if os.path.exists(out_csv):
        res_df = pd.read_csv(out_csv)
    else:
        do_load = False
    if os.path.exists(state_file):
        with open(state_file, "r", encoding="utf-8") as f:
            state = json.load(f)
    else:
        do_load = False
    if not do_load:
        state = {"completed": [], "failed": [], "reason": "begin"}
        res_df = pd.DataFrame(columns=default_columns)
    return state, res_df
