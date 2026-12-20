# AR Structural Biology Viewer

**View molecular structures in augmented reality (AR) with a phone or tablet. No app to install, it's free, and it works on iOS and Android.**

Students scan a QR code, tap a button, and a protein, a DNA double helix or an amino acid appears on their desk. You can turn around it, zoom in, and look at it from every angle.

<img src="Divers/DNA.jpg" alt="DNA double helix displayed in AR on a desk" width="220">

### Try it now

Scan this QR code with your phone's camera:

<img src="QR-Code/DNA.png" alt="QR code: DNA" width="150">

…or open this link on your phone: [DNA in AR](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model3)

---

## Contents

1. [For students: view a model](#1-for-students-view-a-model)
2. [For teachers: use the example models](#2-for-teachers-use-the-example-models)
3. [Create your own models](#3-create-your-own-models)
4. [Host your own models](#4-host-your-own-models)
5. [Requirements and troubleshooting](#5-requirements-and-troubleshooting)
6. [Changelog](#changelog) · [Credits](#credits) · [License](#license)

---

## 1. For students: view a model

1. **Scan the QR code** (or open the link) with your phone or tablet.
2. **Tap the cube icon** at the bottom right of the screen.

   <img src="Divers/ar-icon.png" alt="AR cube icon" width="60">

3. **Point your camera at a flat surface** (table, floor) and move the phone slowly. The model appears in the room around you.

<img src="Divers/DNA.jpg" alt="Model in AR" width="150">

**No AR on your device?** You can still view the model in 3D: tap **Object** (iOS) or **3D** (Android), then rotate it with your finger.

<img src="Divers/1lmb.png" alt="3D view without AR" width="150">

---

## 2. For teachers: use the example models

Every model has its own link with the form:

```
https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=modelXX
```

The page detects the device automatically and loads the right file (USDZ on iOS, GLB on Android).

### Structures

| Structure | Link | QR code |
|---|---|---|
| Alpha helix | [model1](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model1) | <img src="QR-Code/a-helix.png" alt="QR alpha helix" width="100"> |
| Beta sheet | [model2](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model2) | <img src="QR-Code/beta-sheet.png" alt="QR beta sheet" width="100"> |
| DNA | [model3](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model3) | <img src="QR-Code/DNA.png" alt="QR DNA" width="100"> |
| mCherry | [model4](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model4) | <img src="QR-Code/mcherry.png" alt="QR mCherry" width="100"> |
| β-galactosidase | [model5](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model5) | <img src="QR-Code/B-gal.png" alt="QR beta-galactosidase" width="100"> |
| Haemoglobin | [model6](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model6) | <img src="QR-Code/hemo.png" alt="QR haemoglobin" width="100"> |

### The 20 amino acids

| Amino acid | Link | Amino acid | Link |
|---|---|---|---|
| Ala (A) | [model15](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model15) | Leu (L) | [model25](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model25) |
| Arg (R) | [model16](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model16) | Lys (K) | [model26](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model26) |
| Asn (N) | [model17](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model17) | Met (M) | [model27](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model27) |
| Asp (D) | [model18](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model18) | Phe (F) | [model28](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model28) |
| Cys (C) | [model19](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model19) | Pro (P) | [model29](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model29) |
| Gln (Q) | [model20](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model20) | Ser (S) | [model30](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model30) |
| Glu (E) | [model21](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model21) | Thr (T) | [model31](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model31) |
| Gly (G) | [model22](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model22) | Trp (W) | [model32](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model32) |
| His (H) | [model23](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model23) | Tyr (Y) | [model33](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model33) |
| Ile (I) | [model24](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model24) | Val (V) | [model34](https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model34) |

**Classroom tip:** print the QR codes on a handout, a poster or a slide. Students scan them during the lesson, with no account or installation needed.

### See it in action

**mCherry**: today's fluorescent assay is glowing in a vibrant… mCherry!

https://github.com/user-attachments/assets/bfa177a1-5bc0-483a-8956-927bb8eb15a4

**Another way to learn:**

https://github.com/user-attachments/assets/8d391bb7-de8d-4201-99d2-7d9b1601902c

---

## 3. Create your own models

The viewer needs **two files per model**:

| Platform | Format | Folder |
|---|---|---|
| iOS | `.usdz` | `IOS/` |
| Android | `.glb` | `Android/` |

Pick the method that suits you, from the easiest to the most flexible.

### Method A: Mol\* (easiest, no installation)

1. Open the [Mol\* viewer](https://molstar.org/viewer/) and load your structure (a PDB code or a file).
2. Set the representation and colors you want.
3. Export the scene as **GLB** and as **USDZ**.

Done: you can go straight to [section 4](#4-host-your-own-models).

### Method B: PyMOL + `export_ar.py` (one command)

> ⚠️ Requires **Blender**. Check the `BLENDER_BIN` path at the top of `export_ar.py`. The default is the macOS path `/Applications/Blender.app/Contents/MacOS/Blender`.

1. Prepare your scene in PyMOL (representation, colors, orientation).
2. Load the script:
   ```
   run export_ar.py
   ```
3. Export:
   ```
   export_ar my_model
   ```
   Optional settings:
   ```
   export_ar my_model, center_sel=resn GTY, scale_m=0.20
   ```
   - `center_sel`: the selection used to center the model (default: `all`)
   - `scale_m`: the largest dimension of the model in AR, in meters (default: `0.20` = 20 cm)
4. The script creates `Android/my_model.glb` and `IOS/my_model.usdz`.

Note: labels and transparency are switched off automatically, because AR viewers don't display them well.

### Method C: manual pipeline (PyMOL / Chimera → MeshLab → Blender)

Useful for large structures or when you want full control over the model.

1. **Export from PyMOL or Chimera** in **VRML 2** format (`.wrl`).
2. **(Optional) Clean up in MeshLab**, for large models or to fix colors:
   - *Keep the colors* (thanks to @Allister_crow):
     `Filters › Color Creation and Processing › Transfer Color: Vertex to Face`, then
     `Filters › Color Creation and Processing › Transfer Color: Face to Vertex`.
   - *Reduce the file size*: use the decimation and cleaning filters to lower the number of polygons.
   - Save as `.obj` (or `.wrl`).
3. **Convert in Blender**:
   - Enable the **Web3D X3D/VRML2** add-on (`Edit › Preferences › Add-ons`; in Blender 4.2 and later, install it from `Get Extensions` first).
   - Import the file, then check the scale and the orientation.
   - Export as **GLB** (`File › Export › glTF 2.0`) and as **USDZ** (`File › Export › Universal Scene Description`, with a `.usdz` extension).

---

## 4. Host your own models

The site is hosted for free on GitHub Pages. To publish your own models:

### Step 1: Fork and activate the site

1. Click **Fork** at the top of this page.
2. In your fork, go to **Settings › Pages**, then under **Source** choose **GitHub Actions** (the deployment workflow is already included).
3. After a minute or two your site is online at:
   ```
   https://<your-username>.github.io/AR-Structural-Biology/
   ```

> ⚠️ All the links and QR codes for **your** models must use **your** address, not `jmb-scripts.github.io`.

### Step 2: Add your models

There are two ways to do it: with **AR Manager** (recommended), or by hand.

#### Option A: AR Manager (recommended)

AR Manager is a small interface included in this repository. It runs on your computer and opens in your browser. It copies the files, updates `models.json`, creates the QR code and publishes everything for you.

<img src="Divers/ar-manager.png" alt="AR Manager: list of models, 3D preview and QR code" width="700">

**You need:** Python 3.9 or later, git, and an internet connection (for the 3D preview, the QR codes and publishing). There are no Python packages to install.

1. **Clone your fork** to your computer, with [GitHub Desktop](https://desktop.github.com/) or with:
   ```
   git clone https://github.com/<your-username>/AR-Structural-Biology.git
   ```
2. **Start AR Manager** from the cloned folder:
   ```
   python3 ar_manager.py
   ```
   On macOS, you can also double-click `AR-Manager.command`.
3. If it says that your copy is behind GitHub, click **Get the GitHub version**.
4. Click **Add a model**, drop your `.glb` and `.usdz` files, and click **Save**. The next free number is filled in, and the QR code is saved in `QR-Code/`.
5. Check the 3D preview and the size in AR.
6. Click **Publish…**, check the list of files, and confirm. The site updates in 1 to 2 minutes.

Good to know:

- **Nothing is sent to GitHub until you click Publish.** Git must be allowed to push to your fork from your computer.
- The links and QR codes use the address of **your** site automatically.
- If you export your models straight into the `Android/` and `IOS/` folders of the clone (for example with `export_ar.py`), they appear under **Files not yet listed in models.json**: click **Add to list**.
- You can also rename, replace or delete a model. If you delete one, the QR codes already printed for it stop working.
- The preview shows the Android file only. Check the iOS file on an iPhone or iPad.

#### Option B: by hand

**1. Add your files.**

Upload your `.usdz` files to `IOS/` and your `.glb` files to `Android/`.

**2. Declare the model in `models.json`.** Add a line with a new model number:

```json
{
    "model1": { "ios": "a-helix.usdz", "android": "a-helix.glb" },
    "model2": { "ios": "beta-sheet.usdz", "android": "beta-sheet.glb" },
    "model49": { "ios": "my_model.usdz", "android": "my_model.glb" }
}
```

You can also add an optional `"name"` (e.g. `"name": "My model"`): AR Manager displays it in its list, and the viewer ignores it.

Your model is now available at:
```
https://<your-username>.github.io/AR-Structural-Biology/index.html?model=model49
```

**3. Generate the QR code.** The easiest way is the free web page **[Qrcode-easy](https://jmb-scripts.github.io/Qrcode-easy/)**. It runs in your browser, with nothing to install:

1. Open https://jmb-scripts.github.io/Qrcode-easy/
2. Open **Shortcut: link to an AR Structural Biology model**, replace the address with your own site (`https://<your-username>.github.io/AR-Structural-Biology/`), and enter the model number (e.g. `49`). The link is filled in for you.
3. Choose a shape and colors if you like, then click **Download PNG**. Pick **High resolution** for posters.

Then add the PNG to your handout, poster or slides.

<details>
<summary>Prefer the command line? Use the Python script</summary>

Use the script in the `QR-Code/` folder (requires `pip install qrcode[pil]`):

1. Open `QR-Code/Qr-code-v2.py` and replace `base_url` with your own address.
2. Run:
   ```
   python Qr-code-v2.py 49 my_model.png
   ```
   (the first argument is the model number, the second is the image name).

</details>

---

## 5. Requirements and troubleshooting

### Requirements

| | iOS / iPadOS | Android |
|---|---|---|
| Browser | Safari | Chrome |
| AR | AR Quick Look (built in) | A phone that supports ARCore ("Google Play Services for AR") |

### Common problems

- **iPad: the AR button doesn't appear.** Safari is probably showing the desktop version of the site. Tap **aA** in the address bar, then **Request Mobile Website**.
- **Android: AR closes right away.** Check that you are using Chrome and that "Google Play Services for AR" is installed and up to date.
- **The model takes a long time to load.** The file is probably too large. Reduce the number of polygons (see MeshLab in Method C).
- **Something else isn't working.** Add `&debug=1` to the end of the URL to show diagnostic information on screen, for example:
  `https://jmb-scripts.github.io/AR-Structural-Biology/index.html?model=model3&debug=1`

---

## Other tools

- [AR Manager](#4-host-your-own-models): included in this repository, to manage and publish your models.
- [Qrcode-easy](https://jmb-scripts.github.io/Qrcode-easy/): free web page to make styled QR codes for your models.
- [Mol\*](https://molstar.org/viewer/): web-based molecular viewer with GLB/USDZ export.
- [MolAR](https://mtzgroup.github.io/molar/): another AR approach for molecules.

## Contributing

Contributions are welcome! Open an issue or a pull request.

If you use this project in your teaching, take nice AR pictures, or adapted it for your own needs, **please let me know**: your feedback helps me improve the project.

## Changelog

### December 2026: AR Manager

- New tool: `ar_manager.py`, a local interface to add, preview, edit, delete and publish models, with QR codes. See [section 4](#4-host-your-own-models).

### December 2026: Android fix

AR had stopped working on Android: the model did not load and AR closed immediately.

- Fixed a viewer setting that prevented the model from loading on Android.
- The viewer library (`model-viewer`) is now pinned to version 4.1.0, so new releases can no longer break the site.
- Models now load from this GitHub Pages site (`Android/` and `IOS/` folders).
- On Android, AR now opens in Chrome (WebXR) instead of Google Scene Viewer, which recent versions of the Google app close as soon as it opens.
- In AR on Android, models now appear at their real size, as on iOS.
- New diagnostic mode: add `&debug=1` to the URL.

iOS is unchanged.

## Credits

- @Allister_crow, for his walkthrough on using AR in structural biology and the MeshLab color tip.
- ChatGPT, because HTML is not my friend.

## License

Do whatever you want with the scripts, and keep in mind that they were coded by a biochemist, not a web developer. 🙂
