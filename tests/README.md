# Otomatik testler

Gerçek oyun dosyası + taklit THREE / PeerJS / STUN ile Chromium dokunmatik olay hattı.

    pip install playwright && playwright install chromium
    cd tests
    python3 tests.py ../index.html      # tek cihaz: menü, joystick, nişan, ateş, kayıt, ayarlar, bölgesel kalibrasyon
    python3 tests_mp.py ../index.html   # çok cihaz: açık oyunlar listesi, katılma, görünürlük, animasyon, hasar
    python3 tests_rounds.py             # tur kuralları (5 oyuncu)
    python3 tests_modes.py              # ateş modları: iPhone/Android varsayılanı, eski ayar dönüşümü, otomatik ateş

finger.py: konuma bağlı parmak modeli (kenarlarda başparmak dikleşir, temas alanı küçülür).
