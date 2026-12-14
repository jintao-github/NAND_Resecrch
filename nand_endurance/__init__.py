"""Endurance, retention and read-disturb analysis for NAND flash.

The package models the three dominant wear mechanisms of a NAND device, turns
them into error-rate expectations, and produces reports that can be compared
against bench measurements.
"""

__version__ = "0.1.0"

from .config import ExperimentConfig  # noqa: F401

__all__ = ["ExperimentConfig", "__version__"]

