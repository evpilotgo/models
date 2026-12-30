# EVPilot models

Experimental driving models for [EVPilot](https://github.com/evpilotgo/openpilot), for commas with a Chestnut. Use them at your own risk. Keep your hands ready and always be prepared to take over.

To use one, open the big model picker on your comma or the Models page in sunnylink, then **EVPilot Models**. You don't need to download anything here.

## Adding a model

1. Compile it on a comma and copy the `driving_local_..._tinygrad.pkl` file off it.
2. Create a release. The tag is the short name (letters and numbers only, like `rvwf`). The title is what people see in the picker, like `rvwf by Lukas, Rivian (December 30, 2026)`. Keep the date in parentheses at the end.
3. Attach the `.pkl` and publish.

The lists update by themselves in a minute or two, and commas pick them up within about an hour. No EVPilot update is needed. If a model doesn't show up, look for a red X under **Actions**: it says what's wrong.

**Taking a model off:** deleting its release, or marking it as a pre-release, puts everyone who drives it back on the default model.

Don't edit the `.json` files by hand. `build_lists.py` writes them.
