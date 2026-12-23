# Hidden Revenue Audit: a free Claude and ChatGPT skill

Find the revenue sitting in your order history. Upload an order export and get your second-purchase rate, how long customers take to come back, who is slipping away, and what bringing them back is worth.

By [Biju Nambiar](https://www.linkedin.com/in/biju-nambiar/), co-founder of Comsense. It runs in your own Claude or ChatGPT account, so your customer data never comes to me.

**[Download the skill (.zip)](https://github.com/bijuname/hidden-revenue-audit-skill/releases/latest/download/hidden-revenue-audit.zip)** · More at [bijunambiar.com/free-tools](https://bijunambiar.com/free-tools/hidden-revenue-audit)

## What you upload

An order export (CSV or Excel) with order ID, customer ID or email, order date and order value. Shopify, WooCommerce and most store exports work as they are.

## What you get

- Your second-purchase rate and the days customers take to come back
- Monthly cohort retention
- Customer segments from Champions to Lost
- How much revenue sits in one-time buyers and lapsed customers
- What a 2, 5 or 10 point lift in second purchases is worth a year
- A 30-day plan and a holdout test so you can prove the result
- A PDF report with charts

Built for D2C and retail brands with at least a year of order data.

## Install

**Claude (claude.ai or the desktop app):** download the zip above, go to Settings → Capabilities → Skills, and upload it. Then start a chat and say "Run the Hidden Revenue Audit" and attach your export.

**Claude Code:**
```bash
git clone https://github.com/bijuname/hidden-revenue-audit-skill.git ~/.claude/skills/hidden-revenue-audit
```

**ChatGPT:** create a custom GPT, paste `SKILL.md` into its instructions, upload `references/method.md` and `scripts/analyse_orders.py` as knowledge, and turn on Code Interpreter.

## Privacy

Customer emails and phone numbers are turned into anonymous IDs before anything is calculated. The report contains no customer details. Never commit real order data to a fork of this repo.

## Also free

[DPDP Consent Check](https://github.com/bijuname/dpdp-consent-check-skill): score your sign-up and opt-in forms against India's DPDP Rules. Both skills together: [free-skills-for-consumer-brands](https://github.com/bijuname/free-skills-for-consumer-brands).

## Want more like this?

[Marty](https://marty.bijunambiar.com/?utm_source=github&utm_medium=readme&utm_campaign=hidden-revenue-audit) is my calm, free weekly martech newsletter. Five minutes, every Sunday.

## Licence

MIT. See [LICENSE](LICENSE).
