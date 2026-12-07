# Otomatik testler

Gerçek oyun dosyası + taklit THREE / PeerJS / STUN ile Chromium dokunmatik olay hattı.

    pip install playwright && playwright install chromium
    cd tests
    python3 tests.py ../index.html      # tek cihaz: tuşlar, joystick, nişan, ateş, kayıt
    python3 tests_mp.py ../index.html   # çok cihaz: açık oyunlar listesi, katılma, görünürlük, animasyon, isabet
