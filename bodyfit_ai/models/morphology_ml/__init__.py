"""
Body Morphology ML Classification Module.

This module provides ML-based morphology classification using RandomForestClassifier.
"""

from .predict_morphology import MorphologyPredictor, predict_from_dict

__all__ = ['MorphologyPredictor', 'predict_from_dict']


