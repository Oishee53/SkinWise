# 01 Vision and goals

## Problem

Young adults in Bangladesh want a skincare routine but do not see a dermatologist, so they buy from ads, friends and online shops. They waste money and risk irritation or harm because nobody checks their allergies, pregnancy, medicines or how products interact. Full statement: [01-problem.md](20-skinwise-mvp/1-discovery/01-problem.md).

## Vision

SkinWise checks safety first with fixed rules, then suggests one affordable, checkable product at a time, explains why with sources, and follows up. It is not a diagnosis tool.

## Who version 1 is for

Adults 18 and over, in Bangladesh, with mild everyday skin concerns, who read English. Under 18s are turned away.

## Goals (version 1, due 31 December 2026)

| Goal | How we know |
|---|---|
| Red flags never get products | Every case on the red-flag test list ends at an emergency or dermatologist screen |
| Nothing unchecked is recommended | No product is shown without a readable ingredient list |
| Allergies are respected | No recommendation contains an ingredient the user listed |
| The loop works for real people | 5 to 10 test users finish find, patch test and check-in without a safety error |

## Not in version 1

Teen mode, "review my routine" (C3), the standalone routine check screen (C6), label photo reading, Bangla, push or email reminders, selling products, deployment.

## Build order

1. Docker walking skeleton
2. Account, age gate, profile, safety questions, safety gate, doctor screen (A1 to A4)
3. AI search and one product (B1, C1)
4. Ingredients explained (C5)
5. Patch test and reaction chat (C2*, D1)
6. Reaction findings (D2)
7. Check-in (E)
8. Full one-by-one routine plan (C2), only if time is left

Whatever is finished and tested on 31 December is version 1.
