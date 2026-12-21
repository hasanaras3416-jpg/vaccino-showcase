# Takım fotoğrafları

Takım ve Yarışmalar sayfasındaki fotoğraf galerisi bu klasörden beslenir. Liste boşken galeri bölümü sayfada hiç görünmez.

1. Fotoğrafı bu klasöre koyun (JPG veya WebP, uzun kenar en çok 1600 px, tercihen 300 KB altı).
2. `platform/data/project.json` içinde `presentation.competitionMedia` listesine bir kayıt ekleyin:

```json
{ "type": "image", "src": "assets/team/atolye-2027.jpg", "alt": "Takım atölyede şase kaynağı yaparken", "caption": "Atölye, Ocak 2027" }
```

- `alt` fotoğrafı görmeyen biri için kısa bir açıklamadır; zorunludur.
- `caption` isteğe bağlıdır.
- Video için `"type": "video"` ve isteğe bağlı Türkçe altyazı dosyası `"captions": "assets/team/....vtt"` kullanılabilir.
- Yüzü net görünen kişiler için yayından önce izin alın; isim, telefon ve takım numarası yazmayın.
- Değişiklikten sonra `platform/index.html` içindeki `src/app.js?v=…` sürümünü artırın (docs/WORKFLOW.md).
