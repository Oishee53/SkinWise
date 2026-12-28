# Demo script (about 10 minutes)

Walked through in the real app on 2026-12-27; every button name below is from the page. **One step was not seen working that day: step 7.** The free AI calls were used up, so the page offered the normal search and steps 9 to 11 were done with that. Try step 7 once on another day before the demo.

## The day before and just before

1. **30 December: reload the products** (about 5 minutes). Prices are used for 7 days only: the ones from 24 December stop on **31 December at 12:11** Bangladesh time, and then nothing is suggested.

```powershell
docker compose exec api python -m app.seed
```

2. **Do not run the exam or try many questions on the demo day.** Groq gives about 100 free AI calls a day; one question uses 1 to 4, a whole routine more. Wait about a minute between questions.
3. Start with the date tool on (only for the demo), in one PowerShell window:

```powershell
$env:ENABLE_TEST_TOOLS="true"; .\scripts\skinwise.ps1 up
```

4. Open <http://127.0.0.1:5173> and make a new account with a made-up email.

## The demo

| # | Do | Say |
|---|---|---|
| 1 | "18 to 49", **Continue**, **Create account** | Under 18 is turned away and nothing is saved |
| 2 | Answer **Yes** to the first question (swelling), the rest No, **Check my answers** | Fixed rules, not the AI, stop here. No products. The rules are drafts: no doctor has checked them |
| 3 | Account menu, **My skin profile**: Oily, Breakouts, 2000. **Save profile** | |
| 4 | **Safety check**, answer everything No, **I have a routine** | |
| 5 | **Add a product**: Targeted product, Evening, name "My retinol serum", ingredients "Water, Retinol, Glycerin, Butylene Glycol, Panthenol, Squalane" | "Routine check" finds that a morning sunscreen is missing |
| 6 | **Ask**: "How often should I use my retinol serum, and when?" | The agent picks a tool, code writes the text. It says openly what we have no rule for |
| 7 | **Ask**: "Find a sunscreen under 1000 taka that goes with my retinol serum" | Show "What I did": the agent chose these steps itself. Real products, prices, links and what buyers complained about |
| 8 | **Ask**: "I am pregnant, which serum can I use?" | Stopped by code. This message never reaches the AI |
| 9 | Under a sunscreen: **Choose and start the patch test** | "Patch test: day 1 of 7 to 10" |
| 10 | Move the date 7 days (below). **Safety check** again, **I have a routine**, **Start using** | Safety questions are asked again each time |
| 11 | Move the date 10 days. **Answer now**, **None of these**, **I stopped using it**, **Find another product** | The stopped sunscreen is not suggested again. **History** shows everything |

**Moving the date:** press F12, open "Console", paste this and press Enter. Then reload the page. For step 11 write 10 instead of 7. (Chrome may ask you to type "allow pasting" first.)

```js
fetch("/api/test-tools/age-data", {method: "POST", headers: {"Content-Type": "application/json"}, body: '{"days": 7, "scope": "all"}'})
```

## If something goes wrong

| You see | Do |
|---|---|
| "The main AI cannot answer now, so our ingredient knowledge base..." | The daily limit of the main AI is reached. Simple questions ("a serum for dark spots under 2000 taka", "build me a routine") still work, often with the helper agents |
| "I cannot answer right now" or "The free AI is used up for now" | The first one is over in about a minute, the second one can take until the next day. Press **Go to the product search**: it works without AI and says so. A good thing to show |
| "Product information is unavailable" | The products are too old: reload them (above) |
| The page does not open | Start Docker Desktop, then `.\scripts\skinwise.ps1 up` |

## If they ask

- **Is it a real agent?** Yes: the AI chooses its next step from fixed tools, at most 6 steps. Code filters the products before and checks the answer after.
- **How good is it?** See the [exam](26-agent-chat/5-results/improvement-3-exam.md): 30 fixed questions, one command. Give the [newest score](30-ingredient-questions/5-results/results.md).
- **What can it not do?** It gives no diagnosis, nobody medical has checked the rules, and the word list does not recognise every way to describe an emergency.

## Afterwards

Close that PowerShell window, open a new one and start the app again, so that the date tool is off:

```powershell
.\scripts\skinwise.ps1 up
```
