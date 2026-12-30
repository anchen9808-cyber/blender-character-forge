# Release checks

Use Blender's bundled Python with NumPy. From the repository root, run the following commands. Set `python` to the interpreter you want to test.

```sh
python -I -B -X utf8 tests/test_release.py
python -I -B -X utf8 tests/package.py --out ../forge-rc3-build
```

Choose a new output directory outside the repository. The build produces a Skill ZIP and a separate source archive. The public Skill contains 163 files across core, face, atelier, studio and host. The optional examples module is excluded. The case index has download links and integrity hashes only. All scenes and rendered previews stay outside the Skill. The Xiaoxue cover is used for a document image test and stays outside the Skill.

For a Blender runtime check, run `./blender-character-forge/scripts/run.sh doctor` on macOS or Linux, or `.\blender-character-forge\scripts\run.ps1 doctor` in PowerShell.
