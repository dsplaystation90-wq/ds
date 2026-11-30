# DS GAME RENTAL SYSTEM V1 — proyek awal

Isi:
- `tvserver`: aplikasi yang dipasang di Android TV.
- `remote`: aplikasi pengendali di HP Android.

## Penting sebelum dipakai di toko
Ini adalah **MVP/prototipe awal**, bukan salinan aplikasi lama dan belum diuji pada TCL V6C, TCL V5C, atau Coocaa Z65.
Overlay Android biasa TIDAK dijamin tampil di atas input HDMI. Pada banyak TV, gambar HDMI diproses oleh jalur video khusus sehingga aplikasi Android tidak dapat menutupinya. Uji dahulu pada satu TV.
Fitur layar hitam hanya menampilkan overlay hitam; aplikasi ini tidak mematikan daya TV dan tidak memutus HDMI.

## Cara membuka
1. Instal Android Studio di komputer Windows/Mac.
2. Ekstrak ZIP ini.
3. Android Studio > Open > pilih folder `DS_GAME_RENTAL_SYSTEM_V1`.
4. Tunggu Gradle Sync selesai. Jika diminta, instal Android SDK Platform 35 dan JDK 17.
5. Pilih Build > Build Bundle(s) / APK(s) > Build APK(s).
6. APK TV ada di `tvserver/build/outputs/apk/debug/`.
7. APK HP ada di `remote/build/outputs/apk/debug/`.

## Instalasi TV
1. Sambungkan TV dan HP ke Wi-Fi/router yang sama.
2. Instal `tvserver-debug.apk` pada TV (USB atau kirim APK).
3. Buka aplikasi TV, isi nama TV, tekan **Mulai server**.
4. Izinkan "Tampil di atas aplikasi lain" bila diminta.
5. Catat alamat IP TV yang tampil. Contoh `192.168.1.50`.
6. Untuk uji awal, jangan aktifkan auto-start dulu. Android TV dapat membatasi layanan latar belakang.

## Instalasi HP
1. Instal `remote-debug.apk` pada HP Android.
2. Masukkan IP TV (tanpa `http://`) dan port `8765`.
3. Isi durasi dalam menit lalu tekan **Mulai timer**.
4. Overlay timer baru muncul saat sisa waktu <= 5 menit.
5. Uji tombol **Layar hitam** dan **Bangunkan**.

## Perintah jaringan
Remote dan TV harus berada di jaringan lokal yang sama. Router harus mengizinkan komunikasi antarperangkat (AP/client isolation harus mati).
Server memakai port TCP 8765. Jangan meneruskan port ini ke internet.
