# ios

**Boundary:** Swift app and packages. Difficulty comes from the hosted API — there is no on-device model and no local star-mapping copy.

## Packages

| Package | Boundary |
|---|---|
| `Packages/DifficultyAPI` | Client + generated contract types. No schema fork, no scoring. |
| `Packages/DifficultyUI` | One reusable star-rating view for list and detail. Renders `stars` / `reason` only. |

The real foreroute-nav app history is imported here by the owner after the repo is private (RM-1/RM-2). This tree is a placeholder so module boundaries and CI lanes exist now.
