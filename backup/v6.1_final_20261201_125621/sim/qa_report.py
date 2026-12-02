# -*- coding: utf-8 -*-
import os, runpy
HERE = os.path.dirname(os.path.abspath(__file__))
runpy.run_path(os.path.join(HERE, "qa_report_v6.py"), run_name="__main__")
