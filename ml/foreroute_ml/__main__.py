"""Allow `python -m foreroute_ml` to print help; prefer `python -m foreroute_ml.build`."""
from .build import main

if __name__ == "__main__":
    main()
