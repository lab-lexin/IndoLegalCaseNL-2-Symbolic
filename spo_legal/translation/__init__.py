"""Translate a prepared packet into an SR with one of six workflows.

``registry.py`` maps config values to ``workflows/``; each workflow orders
``steps/``; ``runner.py`` runs a step; ``compile/`` builds the final SR.
All checks live in ``spo_legal/checks/``.
"""
