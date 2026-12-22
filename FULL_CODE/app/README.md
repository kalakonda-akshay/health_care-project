# Sahayak Android app (Flutter)

See the project `README.md` at the top of this repository for setup and how to build. In short:

```bash
python prepare_assets.py          # copies shared/rules.json, sections.json and the visit list into assets/
flutter build apk --release --target-platform android-arm64
flutter test                      # 12 tests for the role dashboards and shared store
```
