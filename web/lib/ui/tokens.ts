/**
 * Web mirror of contracts/ui/tokens.json (v0.4).
 * Source of truth: contracts/ui/tokens.json — keep web/lib/ui/tokens.json identical
 * (scripts/check-ui-tokens.sh).
 */

import tokensJson from "./tokens.json";

export const uiTokens = tokensJson;

export const STAR_LEVELS = tokensJson.scale.levels as unknown as readonly [
  1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5,
];

export type StarLevel = (typeof STAR_LEVELS)[number];

export const STAR_GLYPH = tokensJson.starRating.glyph;

export const STRINGS = tokensJson.strings.en;

export const DISTANCE = tokensJson.distance;

export const COLOR = tokensJson.color;

export const STAR_RATING_SIZE = tokensJson.starRating.size;

export const DRIVE_STACK = tokensJson.driveStack;

export const STAR_SKELETON = tokensJson.starRating.skeleton;

export const STAR_MOTION = tokensJson.starRating.motion;

export const EASIEST_DRIVE = tokensJson.starRating.easiestDrive;
