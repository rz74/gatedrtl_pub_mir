"""Evaluation tiers. Each tier is a function (task, candidate, workdir, cfg) -> result dict.

Every result dict carries at least: ``ok`` (bool), ``status`` (str), ``runtime_s``, ``cpu_s``.
"""
