"""Odaların vitrin bilgileri: ad, açıklama, olanaklar ve görseller.

İş kuralları (kapasite, fiyat, uygunluk) models.py ve hotel_service.py içinde kalır.
Bu modül yalnızca arayüzde gösterilecek tanıtım metnini tutar.
"""
import json
from pathlib import Path

folder = Path(__file__).resolve().parent / "static" / "img"

catalog = {
    101: dict(name="Peri Bacası Odası", tagline="Tek kişilik, sessiz bir kaçış",
              description="Volkanik tüfe oyulmuş tonozlu tavanı ve el dokuması duvar halısıyla "
                          "yalnız seyahat edenler için sıcak, sakin bir kaya odası.",
              features=["Doğal kaya tavan", "Ferforje yatak", "Ücretsiz Wi-Fi", "Kahvaltı dahil"]),
    102: dict(name="Güvercinlik Odası", tagline="Vadiye bakan pencere",
              description="Güvercinlik Vadisi'ne açılan penceresi, taş banyosu ve geniş çift kişilik "
                          "yatağıyla çiftler için aydınlık bir oda.",
              features=["Vadi manzarası", "Taş banyo", "Çift kişilik yatak", "Kahvaltı dahil"]),
    201: dict(name="Kaya Kemer Odası", tagline="Gerçek bir mağara deneyimi",
              description="Kemerli girişi ve oyma nişleriyle yüzyıllık bir kaya evinden dönüştürülmüş, "
                          "yazın serin, kışın ılık kalan romantik oda.",
              features=["Kemerli giriş", "Oyma nişler", "Avlu erişimi", "Kahvaltı dahil"]),
    202: dict(name="Uçhisar Aile Odası", tagline="Dört kişilik geniş aile odası",
              description="İki ayrı yatağı, oturma köşesi ve mermer banyosuyla ailelerin rahatça "
                          "yerleşebileceği, el dokuması halılarla döşeli ferah oda.",
              features=["İki ayrı yatak", "Oturma köşesi", "Mermer banyo", "Kahvaltı dahil"]),
    301: dict(name="Göreme Kral Süiti", tagline="Terasıyla otelin en özel odası",
              description="Özel terasından sabah balonları izlenen, geniş yatak odası ve oturma "
                          "alanı bulunan süit. Özel günler için tasarlandı.",
              features=["Özel teras", "Balon manzarası", "Oturma alanı", "Kahvaltı dahil"]),
}


def info(room):
    """Odanın tanıtım bilgisini döndürür. Katalogda olmayan oda için sade bir varsayılan üretir."""
    extra = catalog.get(room.number, dict(
        name=f"{room.kind} {room.number}", tagline="Kapadokya taşından bir oda",
        description="Kaya otelimizin konforlu odalarından biri.", features=["Kahvaltı dahil"]))
    images = [f"/static/img/{room.number}-{i}.jpg" for i in range(1, 4)
              if (folder / f"{room.number}-{i}.jpg").exists()]
    return {**extra, "images": images}


def credits():
    """Kullanılan fotoğrafların yazar ve lisans bilgisi (Creative Commons atıf zorunluluğu)."""
    try:
        return json.loads((folder / "kaynaklar.json").read_text(encoding="utf8"))
    except (OSError, ValueError):
        return []
