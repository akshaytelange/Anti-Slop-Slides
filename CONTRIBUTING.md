# Contributing

The fastest way to make this better is to break it.

## Report a break

Open an issue with the **It broke** template and include:

1. The `.pptx` that fooled the auditor, or a screenshot if the deck is confidential. Strip client names and real numbers first.
2. The exact command you ran.
3. What the auditor or builder did, and what you expected.

Two kinds of reports help most:

- **Missed slop:** a slide that obviously looks AI-made but scores READY.
- **False alarm:** a clean, human-made slide that gets flagged.

## Send a fix

1. Fork the repo and create a branch.
2. Keep changes small and focused on one tell or one bug.
3. Before you open a pull request, run:

   ```bash
   pip install python-pptx
   python scripts/build_deck.py examples/q2_showcase_v2_spec.json --out /tmp/showcase.pptx
   python scripts/audit_deck.py /tmp/showcase.pptx      # should stay 100/100 READY
   python scripts/build_deck.py examples/q2_delivery_spec.json --out /tmp/delivery.pptx
   python scripts/audit_deck.py /tmp/delivery.pptx      # should stay READY
   ```

4. If you add a new check, add a sentence to `references/rules-31-tells.md` or `references/gates.md` explaining which tell it covers.
5. Never commit real client or employer data. Examples must be synthetic.

By contributing, you agree that your contribution is released under the MIT License.

## After changing a script or a shared layout

Run `python3 scripts/check_skill_files.py --update` and commit `skill_files.json`. The file lets a deck run tell that it has not altered the checks or the shared layouts; a test fails when it is out of date.
