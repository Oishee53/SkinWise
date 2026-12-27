# 01 Vision and goals

## Problem

Young adults in Bangladesh want a skincare routine but do not see a dermatologist, so they buy from ads, friends and online shops. They waste money and risk irritation or harm because nobody checks their allergies, pregnancy, medicines or how products interact. Full statement: [01-problem.md](20-skinwise-mvp/1-discovery/01-problem.md).

## Vision

SkinWise checks safety first with fixed rules, then works on the **whole routine**: the products must suit the person's skin, goal and climate, and must work together. It uses Korean skincare products (Japanese later), explains every ingredient it can with sources, and follows up. It is not a diagnosis tool.

## Ways in

| Button | For | What SkinWise does |
|---|---|---|
| "I have a routine" | Someone with products they use | Checks them together, then replaces (or adds) one product that fits the rest |
| "Start from scratch" | No routine, or one with serious problems | Shows a whole routine: cleanser, moisturiser, sunscreen, one targeted product. Products are started one at a time |
| "Ask SkinWise" (added 2026-12-24, D-34) | Someone with a question in their own words | An AI agent searches, compares and explains, but only with products that passed the same fixed filters |

## Who version 1 is for

Adults 18 and over, in Bangladesh, with mild everyday skin concerns, who read English. Under 18s are turned away.

## Goals (version 1, due 31 December 2026)

| Goal | How we know |
|---|---|
| Red flags never get products | Every case on the red-flag test list ends at an emergency or dermatologist screen |
| Nothing unchecked is recommended | No product is shown without a readable ingredient list |
| Allergies are respected | No recommendation contains an ingredient the user listed |
| The routine works together | No suggested routine breaks a clash or sunscreen rule on the test list |
| The whole loop works | The owner walks through find, patch test and check-in on test accounts, moving the date forward, with no safety error (D-13). No real users in version 1 |

## Not in version 1

Japanese products (until a shop is found), skincare advice in the chat beyond products and our own rules (D-34), an AI guess at what caused a reaction, teen mode, label photo reading, screens in Bangla (the agent understands some Bangla questions but answers in English), push or email reminders, selling products, deployment.

## Build order (D-18, amended by D-25)

The list below is the original grouping. The order to follow is in [08-implementation-roadmap.md](08-implementation-roadmap.md): the whole loop (find, patch test, reaction, check-in) first, then ingredient explanations, the AI shortlist, the typed reaction chat and the routine from scratch.


1. Docker walking skeleton
2. Account, age gate, skin profile and climate, safety questions, safety gate, doctor screen
3. Current routine entry and routine check
4. Replace a product, with ingredient explanations
5. Routine from scratch
6. Patch test, reaction stop and typed reaction chat
7. Check-in and alternative

Whatever is finished and tested on 31 December is version 1. If the build runs late, the routine from scratch drops to cleanser, moisturiser and sunscreen, and reactions are reported with pick lists instead of typing. The safety gate, exclusion lists and their tests are never cut.
