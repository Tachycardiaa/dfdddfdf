# SurgicalCount - Python kurmadan Windows EXE

Bu paket, **SurgicalCount PC v1.1** kaynak kodu uzerinden, varsayilan **%75 guven esigi** ile bir Windows `.exe` derlemek icin hazirlanmistir. Kullanicinin Windows bilgisayarina Python yuklemesi **gerekmez**. Derleme, GitHub Actions'in Windows sunucusunda yapilir.

**Bu ZIP dosyasi EXE degildir.** Derleme kodlari ve ayarlari icerir. Derlenen EXE bu ortamda test edilememistir. GitHub'daki Windows derlemesinin basarili olmasi gerekir.

## Sadece web tarayicisi ile ucretsiz olustur (GitHub Actions)

1. [GitHub](https://github.com/) hesabina gir. Yeni bir repository olustur (or. `surgicalcount-windows`). Public repo secersen kaynak kodun herkese acik olur; **best.pt dosyasini yukleme**. Ozel depo ve kullanim kotasi da mumkun.
2. Repo icerisinde **Add file > Upload files** secerek bu paketteki `app.py`, `requirements-build.txt`, `README_CALISTIRMA_TR.txt`, `BASLAT_EXE.bat`, `MODEL_BURAYA_KOY.txt` dosyalarini yukle, **Commit changes** sec.
3. Repo'da **Add file > Create new file** sec. Dosya adini **`.github/workflows/windows-exe.yml`** yaz. ZIP icindeki ayni isimli dosyanin tum icerigini kopyalayip yapistir ve **Commit changes** sec. (Bu adim workflow dosyasinin dogru dizinde olmasi icin gereklidir.)
4. Repo'nun **Actions** sekmesine gir, soldan **SurgicalCount Windows EXE olustur**'u sec, **Run workflow**'a bas.
5. Calisma **yesil** olursa, calisma sayfasinin altindaki **Artifacts > SurgicalCount_Windows_EXE** baglantisindan ZIP indir.
6. ZIP'i ayikla. **Elindeki `best.pt` dosyasini `SurgicalCount.exe` ile ayni klasore kopyala.** `BASLAT_EXE.bat` veya `SurgicalCount.exe`'ye cift tikla.

> Ilk kez GitHub Actions kullanirken hesabinda veya depoda Actions'in etkin olmasi gerekir. Windows bulut derlemesi basarisiz olursa logu paylas. Uygulamanin laptop kamerasi ile son dogrulamasi yapilmadi.

## Bilgisayarda Python zaten olanlar icin alternatif

`build_windows.bat` dosyasi Python 3.11 yuklu bir **Windows derleme bilgisayarinda** calistirilabilir. **Derlemeyi alan hedef bilgisayarda Python'a ihtiyac yoktur.**

## EXE'nin icinde ne var?

Python yorumlayicisi, OpenCV, Ultralytics ve CPU icin PyTorch kutuphaneleri. Bu nedenle EXE buyuk olabilir ve ilk acilista gecikme olabilir. Model `best.pt` haric tutulmustur (modeli yenilerken EXE'yi tekrar derlemeye gerek kalmaz).

## Uyari

Bu arastirma prototipi hasta uzerinde cerrahi materyal sayim yerine gecmez. Urunu kamuya acik dagitmayi veya ticari kullanimini planliyorsan Ultralytics/AGPL lisans kosullarini incelemelisin.
