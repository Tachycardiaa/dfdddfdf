SURGICALCOUNT - Windows EXE
----------------------------
Bu bir klinik kullanim icin onaylanmis cerrahi sayim sistemi degildir.

Calistirma:
1) GitHub Actions'tan indirdigin SurgicalCount_Windows_EXE.zip dosyasini ayikla.
2) best.pt dosyasini SurgicalCount.exe ile AYNI KLASORE koy.
3) BASLAT_EXE.bat dosyasina veya SurgicalCount.exe dosyasina cift tikla.
   Python kurmana gerek yoktur.
4) Laptop kamera izni acik olmali; kamera 0 calismazsa komut satirindan
   SurgicalCount.exe --camera 1 komutunu dene.

Islevler:
- Ilk esik %75 (0.75)
- YUKARI OK: Daha hassas, esigi dusurur (daha fazla yanlis pozitif olabilir)
- ASAGI OK: Daha secici, esigi yukseltir
- S: Ham fotograf kaydet
- Q/ESC: Cikis
- +/-: Manuel sayac
- R: Sifirla
- P: Duraklat
- C: Sayimi yeniden etkinlestir (kilit suresi bittiyse)
- En az 5 tutarli kare ve 0.45 sn dogrulama
- 2 saniye sayim kilidi ve bezin goruntuden cikmasini bekleme

Notlar:
- CPU versiyonu: CUDA/NVIDIA hızlandırması paketlenmedi; Intel/AMD ve NVIDIA
  ekran kartli bilgisayarlarda CPU ile calisir. EXE buyuk olabilir, ilk acilis yavas olabilir.
- Kamera penceresi kapaninca ornek_kareler/ ve sayim_kayitlari/ klasorlerine
  kayitlar yapilir.
- Windows SmartScreen imzasiz EXE icin uyari verebilir.
- EXE/Model guvenilir kaynaktan gelmeli.
- Gerektiginde Microsoft Visual C++ Redistributable x64 kurulumu gerekebilir.
