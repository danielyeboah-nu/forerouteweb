# DifficultyUI

**Boundary:** one reusable SwiftUI star-rating component for route list and detail.

Displays `DifficultyDisplayState` from DifficultyAPI (`rated` / `notEnoughData` / `loading`). Stars follow `higher_stars_safer` (5★ safest → 1★ riskiest). Must not import ML code or compute ratings locally.
