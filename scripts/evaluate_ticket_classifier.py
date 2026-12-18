"""Train and evaluate the TF-IDF/logistic-regression category baseline."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from support_app.ai import train_category_model


if __name__ == "__main__":
    _model, metrics = train_category_model()
    print(json.dumps(metrics, indent=2))
