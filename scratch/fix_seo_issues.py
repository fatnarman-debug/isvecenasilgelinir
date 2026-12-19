#!/usr/bin/env python3
"""
Fix all Google Search Console SEO issues:
1. Add canonical tags to all HTML files missing them
2. Update sitemap.xml with missing blog posts and remove dead URLs
3. Handle duplicate/redirect issues
"""
import os
import re
from datetime import date

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BASE_URL = "https://isvecenasilgelinir.com"
TODAY = date.today().strftime("%Y-%m-%d")

# ─────────────────────────────────────────────
# 1. MAP: local path → canonical URL
# ─────────────────────────────────────────────
URL_MAP = {
    "index.html": f"{BASE_URL}/",
    "blog/index.html": f"{BASE_URL}/blog/",
    "hakkimizda/index.html": f"{BASE_URL}/hakkimizda/",
    "hizmetlerimiz/index.html": f"{BASE_URL}/hizmetlerimiz/",
    "hukuki-yardim/index.html": f"{BASE_URL}/hukuki-yardim/",
    "iletisim/index.html": f"{BASE_URL}/iletisim/",
}

# Auto-generate blog URL mappings from blog directories
blog_dir = os.path.join(BASE_DIR, "blog")
SKIP_DIRS = {"auto-drafts"}  # These should NOT be indexed

for entry in os.listdir(blog_dir):
    entry_path = os.path.join(blog_dir, entry)
    if os.path.isdir(entry_path) and entry not in SKIP_DIRS:
        index_file = os.path.join(entry_path, "index.html")
        if os.path.exists(index_file):
            rel_key = f"blog/{entry}/index.html"
            URL_MAP[rel_key] = f"{BASE_URL}/blog/{entry}/"

# ─────────────────────────────────────────────
# 2. ADD CANONICAL TAGS TO HTML FILES
# ─────────────────────────────────────────────
def add_canonical(filepath, canonical_url):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Yonlendirme saplamalarina dokunma: onlarin canonical'i kendilerini degil
    # yonlendirdikleri yaziyi gostermek zorundadir.
    if 'http-equiv="refresh"' in content and 'Yönlendiriliyor' in content:
        return
    
    # Skip if already has canonical
    if 'rel="canonical"' in content:
        # Update existing canonical to correct URL
        old = re.search(r'<link rel="canonical"[^>]+>', content)
        if old:
            current = old.group(0)
            if canonical_url not in current:
                new_tag = f'<link rel="canonical" href="{canonical_url}">'
                content = content.replace(current, new_tag)
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(content)
                print(f"  UPDATED canonical: {filepath}")
            else:
                print(f"  SKIP (already correct): {filepath}")
        return
    
    # Add canonical tag after <meta charset or first <meta
    new_tag = f'    <link rel="canonical" href="{canonical_url}">\n'
    
    # Insert after </title> or before </head> as fallback
    if '</title>' in content:
        content = content.replace('</title>', f'</title>\n{new_tag}', 1)
    elif '<meta charset' in content.lower():
        # Find the charset line and insert after it
        content = re.sub(r'(<meta charset[^>]+>)', r'\1\n' + new_tag.rstrip(), content, count=1)
    else:
        content = content.replace('</head>', f'{new_tag}</head>', 1)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"  ADDED canonical: {filepath}")

print("\n=== STEP 1: Adding/Fixing Canonical Tags ===")
for rel_path, canonical_url in URL_MAP.items():
    filepath = os.path.join(BASE_DIR, rel_path)
    if os.path.exists(filepath):
        add_canonical(filepath, canonical_url)
    else:
        print(f"  FILE NOT FOUND: {filepath}")

# ─────────────────────────────────────────────
# 3. FIX NOINDEX IN auto-drafts (add robots noindex)
# ─────────────────────────────────────────────
print("\n=== STEP 2: Checking auto-drafts folder ===")
auto_drafts_dir = os.path.join(BASE_DIR, "blog", "auto-drafts")
if os.path.exists(auto_drafts_dir):
    for fname in os.listdir(auto_drafts_dir):
        fpath = os.path.join(auto_drafts_dir, fname)
        if fname.endswith('.html') and os.path.isfile(fpath):
            with open(fpath, 'r', encoding='utf-8') as f:
                content = f.read()
            if 'noindex' not in content:
                # Add noindex to drafts
                noindex_tag = '    <meta name="robots" content="noindex, nofollow">\n'
                content = content.replace('</head>', f'{noindex_tag}</head>', 1)
                with open(fpath, 'w', encoding='utf-8') as f:
                    f.write(content)
                print(f"  Added noindex to draft: {fname}")
            else:
                print(f"  SKIP (already noindex): {fname}")

# ─────────────────────────────────────────────
# 4. GENERATE UPDATED SITEMAP.XML
# ─────────────────────────────────────────────
print("\n=== STEP 3: Rebuilding sitemap.xml ===")

# Priority rules
def get_priority(url):
    if url == f"{BASE_URL}/":
        return "1.0"
    if "/blog/" == url[len(BASE_URL):len(BASE_URL)+6]:
        path = url[len(BASE_URL):]
        # High value blog posts
        if any(k in path for k in ["vatandaslik", "doktora-arastirmaci", "bosanma", "vergi", "maas", "is-bulma", "sirket", "hemsire", "doktor"]):
            return "0.9"
        return "0.8"
    if url == f"{BASE_URL}/blog/":
        return "0.9"
    return "0.8"

# Date map for known posts (don't backdate new ones)
DATE_MAP = {
    f"{BASE_URL}/blog/isvec-issizlik-oranlari-dusuyor-arbetsformedlingen-prognoz-2026/": "2026-12-19",
    f"{BASE_URL}/blog/isvec-arbetsformedlingen-issizlik-prognozu-2026-2028/": "2026-12-18",
    f"{BASE_URL}/blog/isvecte-uzun-sureli-hastalik-odemeleri-ve-farklari-2026/": "2026-12-16",
    f"{BASE_URL}/blog/forsakringskassan-uzun-sureli-hastalik-odemeleri-sjukpenning-sjukersattning/": "2026-12-15",
    f"{BASE_URL}/blog/isvec-issizlik-oranlari-kasim-2026-arbetsformedlingen/": "2026-12-14",
    f"{BASE_URL}/blog/isvec-isssizlik-oranlari-kasim-2026-arbetsformedlingen/": "2026-12-13",
    f"{BASE_URL}/blog/isvec-issizlik-orani-kasim-2026-arbetsformedlingen/": "2026-12-12",
    f"{BASE_URL}/blog/2027-kommuntal-ve-yeni-bosattningslag-duyurusu/": "2026-12-11",
    f"{BASE_URL}/blog/isvecte-ebeveyn-iznini-en-cok-ve-en-az-paylasan-meslekler-2026/": "2026-12-09",
    f"{BASE_URL}/blog/isvec-mesleklere-gore-ebeveyn-izni-istatistikleri-2026/": "2026-12-08",
    f"{BASE_URL}/blog/for-suringaskassan-2026-parental-leave-statistics-by-profession/": "2026-12-07",
    f"{BASE_URL}/blog/isvec-mesleklere-gore-ebeveyn-izni-istatistikleri-2026/": "2026-12-06",
    f"{BASE_URL}/blog/isvecte-mesleklere-gore-epesef-ebeveyn-izni-dagilimi-2026/": "2026-12-05",
    f"{BASE_URL}/blog/isvecte-ebeveyn-izni-ve-meslek-gruplari-istatistikleri-2026/": "2026-12-04",
    f"{BASE_URL}/blog/isvecte-mesleklere-gore-ebeveyn-izni-istatistikleri-2026/": "2026-12-03",
    f"{BASE_URL}/blog/isvec-yeni-hukumet-centerpartiet-ministrar-2026/": "2026-12-02",
    f"{BASE_URL}/blog/isvec-hukumeti-krizdeki-stegraya-destek-arastiriyor/": "2026-11-30",
    f"{BASE_URL}/blog/isvec-centerpartiet-hukumet-krizi-2026-bolunme-riski/": "2026-11-29",
    f"{BASE_URL}/blog/isvec-secmen-davranisi-2026-indikator-opinion-anketi/": "2026-11-28",
    f"{BASE_URL}/blog/isvec-siyasetinde-merkez-partisi-sd-isbirligi-krizi-2026/": "2026-11-27",
    f"{BASE_URL}/blog/isvec-merkez-parti-bolunme-kristersson-hukumeti/": "2026-11-26",
    f"{BASE_URL}/blog/isvec-migrationsverket-genc-yetiskin-sinir-disi-ertelemesi-2026/": "2026-11-25",
    f"{BASE_URL}/blog/isvec-hukumet-kurma-cikmazi-sosyal-demokratlar-sol-parti-gerilimi/": "2026-11-23",
    f"{BASE_URL}/blog/isvec-emeklilik-sistemi-gas-destegi-2028/": "2026-11-22",
    f"{BASE_URL}/blog/isvec-sosyal-sigorta-sisteminde-cinsiyet-esitsizligi-forsakringskassan-raporu/": "2026-11-21",
    f"{BASE_URL}/blog/isvec-rus-sporculara-schengen-vizesi-yasagi-2026/": "2026-11-20",
    f"{BASE_URL}/blog/iran-ve-libanon-siginma-kararlari-goc-dairesi-beslutspaus-sona-erdi/": "2026-11-19",
    f"{BASE_URL}/blog/isvec-goc-gundemi-2026-kasim-guncel-migr-verket-raporu/": "2026-11-18",
    f"{BASE_URL}/blog/isvec-evsizler-halk-kaydi-girisimi-2026/": "2026-11-16",
    f"{BASE_URL}/blog/isvec-sol-parti-hukumet-krizi-tidö-light/": "2026-11-15",
    f"{BASE_URL}/blog/isvec-issizlik-orani-son-uc-yilin-en-dusu/": "2026-11-14",
    f"{BASE_URL}/blog/isvec-personel-kayit-defteri-denetim-kurallari-2027/": "2026-11-13",
    f"{BASE_URL}/blog/isvec-vatandaslik-iptali-yeni-yasa-2027/": "2026-11-12",
    f"{BASE_URL}/blog/isvec-siyasetinde-son-durum-sosyal-demokratlar-oy-kaybediyor-mu/": "2026-11-11",
    f"{BASE_URL}/blog/isvec-taxi-kontrol-vergi-kacakciligi-skatteverket-dac7/": "2026-11-10",
    f"{BASE_URL}/blog/isvec-sol-parti-hukumet-krizi-analizi-2026/": "2026-11-09",
    f"{BASE_URL}/blog/isvec-babalar-gunu-duygusal-kutlamalar-2026/": "2026-11-08",
    f"{BASE_URL}/blog/7-kasim-2026-isvec-ve-dunya-gundeminden-son-dakika-haberleri/": "2026-11-07",
    f"{BASE_URL}/blog/isvec-svt-deepfake-stres-testi-ai-haberleri-medya/": "2026-11-06",
    f"{BASE_URL}/blog/isvec-sosyal-guvenlik-harcamalari-bnp-oranina-gore-ab-ikinci-en-dusuk/": "2026-11-05",
    f"{BASE_URL}/blog/isvec-en-cok-hastalanan-meslekler-forsakringskassan-istatistikleri-2026/": "2026-11-04",
    f"{BASE_URL}/blog/isvec-lidingo-daki-rus-casus-evi-bosaldi/": "2026-11-02",
    f"{BASE_URL}/blog/isvec-askeri-rezerv-krizi-repmånad-degisikligi/": "2026-11-01",
    f"{BASE_URL}/blog/isvec-gotland-aciklarinda-gemi-kontrolu-polisten-rutin-uygulama/": "2026-10-31",
    f"{BASE_URL}/blog/isvec-yilbasi-alisverisi-neden-erken-basliyor-2026/": "2026-10-30",
    f"{BASE_URL}/blog/isvecte-issizlik-azalmaya-devam-ediyor-3-ceyrek-2026/": "2026-10-29",
    f"{BASE_URL}/blog/isvec-secim-kurumu-erken-secime-haziriz/": "2026-10-28",
    f"{BASE_URL}/blog/migrationsverket-yeni-hukuk-direktoru-adrian-engman/": "2026-10-27",
    f"{BASE_URL}/blog/isvec-emlak-vergisi-degerlemesi-son-dakika-ipuclari-2026/": "2026-10-26",
    f"{BASE_URL}/blog/isvec-storm-boelo-sari-uyarilar-2026/": "2026-10-25",
    f"{BASE_URL}/blog/google-finlandiya-cevre-ihlali-isvec-gocmen-yasal-uyarilar/": "2026-10-24",
    f"{BASE_URL}/blog/isvec-emeklilik-kurumu-hatali-odemeler-2026/": "2026-10-23",
    f"{BASE_URL}/blog/isvec-kvarskatt-onleme-jamkning-basvurusu/": "2026-10-22",
    f"{BASE_URL}/blog/isvec-emeklilik-gelir-primi-artisi-2027/": "2026-10-21",
    f"{BASE_URL}/blog/isvec-kvot-multeci-sayisi-artisi-2026/": "2026-10-20",
    f"{BASE_URL}/blog/isvec-vab-guncel-kurallar-2026/": "2026-10-19",
    f"{BASE_URL}/blog/isvec-premie-emeklilik-fon-secimi-memnuniyet-raporu-2026/": "2026-10-18",
    f"{BASE_URL}/blog/isvec-issizlik-orani-eylul-2026-dusuyor/": "2026-10-17",
    f"{BASE_URL}/blog/isvec-iran-lubnan-siginma-kararlari-askiya-alindi-2027/": "2026-10-16",
    f"{BASE_URL}/blog/isvec-gocmen-daresi-iran-lubnan-iltica-kararlarini-askiya-aldi-2027/": "2026-10-15",
    f"{BASE_URL}/blog/isvec-genclik-sinir-disi-yasasi-politik-cikmaz/": "2026-10-14",
    f"{BASE_URL}/blog/isvecte-hastalik-izinleri-azaliyor/": "2026-10-13",
    f"{BASE_URL}/blog/britax-romer-baby-safe-pro-oto-koltugu-geri-cagirma-isvec/": "2026-10-12",
    f"{BASE_URL}/blog/nepal-yeni-sel-felaketi-budhi-gandaki-nehri-tasti-ve-binalari-surukledi/": "2026-10-11",
    f"{BASE_URL}/blog/isvec-demokratlari-basortusu-yasagi-gencleri-kaybetti/": "2026-10-10",
    f"{BASE_URL}/blog/venezuela-baskanlik-secimleri-machado-2027/": "2026-10-09",
    f"{BASE_URL}/blog/isvec-parti-liderleri-lidingo-zirvesi-hukumet-gorusmeleri/": "2026-10-08",
    f"{BASE_URL}/blog/isvec-350-kvota-multecisi-kabul-edecek-2026/": "2026-10-07",
    f"{BASE_URL}/blog/isvecten-polonyaya-patriot-hava-savunma-sistemi/": "2026-10-06",
    f"{BASE_URL}/blog/isvec-sverigedemokraterna-komite-degisiklikleri-2026/": "2026-10-05",
    f"{BASE_URL}/blog/isvec-secim-2026-kizil-yesil-partiler-ekonomi-uzlasmazligi/": "2026-10-04",
    f"{BASE_URL}/blog/isvec-valfusk-iddialari-uluslararasi-yayilim/": "2026-10-03",
    f"{BASE_URL}/blog/isvec-yeni-aile-birlesimi-kurallari-gencler-icin-yeni-haklar-2026/": "2026-10-02",
    f"{BASE_URL}/blog/isvec-yeni-multeci-kabul-yasasi-2026/": "2026-10-01",
    f"{BASE_URL}/blog/isvec-gonullu-geri-donus-destekleri-migrationsverket-2026/": "2026-09-30",
    f"{BASE_URL}/blog/isvec-erkeklerin-dis-hekimi-ziyaretleri-azaliyor/": "2026-09-29",
    f"{BASE_URL}/blog/isvec-hukumet-kurma-krizi-2026-s-v-iliskisi/": "2026-09-28",
    f"{BASE_URL}/blog/isvec-is-dunyasi-centerpartiet-baskisi-2026/": "2026-09-27",
    f"{BASE_URL}/blog/rakhmat-akilovun-cezaevi-gerilimi-yeni-gelismeler/": "2026-09-26",
    f"{BASE_URL}/blog/isvecli-gazeteci-lubnan-cinayet-sorusturmasi/": "2026-09-25",
    f"{BASE_URL}/blog/migrationsverkets-yeni-logo-ve-anlami/": "2026-09-24",
    f"{BASE_URL}/blog/isvec-secim-hileleri-valfusk-2026-hukuki-boyutlari/": "2026-09-23",
    f"{BASE_URL}/blog/isvec-gocmenlik-cin-operasyonlari-pekin-tasinma-rehberi/": "2026-09-22",
    f"{BASE_URL}/blog/isvec-secim-sonuclari-sonrasi-hukumet-kurma-sureci-ve-siyasi-dinamikler/": "2026-09-21",
    f"{BASE_URL}/blog/isvec-secim-sistemi-malmo-vekili-tartismasi-2026/": "2026-09-20",
    f"{BASE_URL}/blog/isvec-demokratlarinin-secim-kaybi-parti-ici-catismayi-tetikleyebilir-2026/": "2026-09-19",
    f"{BASE_URL}/blog/isvec-hukmet-kurma-krizi-c-ve-v-partileri-arasindaki-cikmaz-2026/": "2026-09-18",
    f"{BASE_URL}/blog/isvec-iskur-isizlik-raporu-agustos-2026/": "2026-09-17",
    f"{BASE_URL}/blog/isvec-2026-secimleri-valstudion-canli-yayin/": "2026-09-16",
    f"{BASE_URL}/blog/candy-crush-grev-kollektif-is-sozlesmesi-isvec/": "2026-09-15",
    f"{BASE_URL}/blog/isvec-secim-anketleri-2026-svt-valu-hatalari/": "2026-09-14",
    f"{BASE_URL}/blog/isvec-2026-secimleri-erken-oy-gecikmeleri/": "2026-09-13",
    f"{BASE_URL}/blog/isvec-2026-genel-secim-sonuclari-ne-zaman-aciklanacak/": "2026-09-12",
    f"{BASE_URL}/blog/isvec-siyasetinde-somurtuk-tartismasi-akesson-andersson/": "2026-09-11",
    f"{BASE_URL}/blog/isvecte-hukumet-kurma-sureci-2026-secimleri-sonrasi/": "2026-09-10",
    f"{BASE_URL}/blog/isvec-secim-2026-yapay-zeka-parti-manifestolari/": "2026-09-09",
    f"{BASE_URL}/blog/migrationsverket-yeni-iletisim-direktoru-eva-carlstedt/": "2026-09-08",
    f"{BASE_URL}/blog/isvec-emlak-vergisi-degerleri-dusuyor-2026/": "2026-09-07",
    f"{BASE_URL}/blog/trafikverket-yeni-ingilizce-istasyon-anonslari-isvec/": "2026-09-06",
    f"{BASE_URL}/blog/isvec-sol-parti-ve-sosyal-demokratlar-koalisyon-gorusmeleri/": "2026-09-05",
    f"{BASE_URL}/blog/isvecte-yukselen-enerji-fiyatlari-2026-kis-beklentileri/": "2026-09-04",
    f"{BASE_URL}/blog/isvec-insaat-sektorunde-skatteverketten-habersiz-denetimler-2026/": "2026-09-03",
    f"{BASE_URL}/blog/ulrika-karlsson-migrationsverket-yeni-basin-sozcusu/": "2026-09-02",
    f"{BASE_URL}/blog/migrationsverket-yeni-basin-sefi-ulrika-karlsson/": "2026-09-01",
    f"{BASE_URL}/blog/migrationsverket-yeni-basin-sefi-ulrika-karlsson/": "2026-08-31",
    f"{BASE_URL}/blog/ulrika-karlsson-migrationsverket-yeni-basin-muduru/": "2026-08-30",
    f"{BASE_URL}/blog/isvec-guvencesiz-calisanlar-hastalik-parasi-az-kullaniyor/": "2026-08-30",
    f"{BASE_URL}/blog/isvecte-issizlik-oranlari-dususte-2026-ikinci-ceyrek/": "2026-08-30",
    f"{BASE_URL}/blog/migrationsverket-yeni-basin-direktoru-ulrika-karlsson-atandi/": "2026-08-30",
    f"{BASE_URL}/blog/isvec-secim-kampanyasinda-antisemitizm-gerilimi/": "2026-08-29",
    f"{BASE_URL}/blog/isvec-guvencesiz-istihdam-ve-hastalik-odenegi/": "2026-08-29",
    f"{BASE_URL}/blog/isvec-issizlik-orani-azaliyor-2026-ikinci-ceyrek-analizi/": "2026-08-29",
    f"{BASE_URL}/blog/migrationsverket-yeni-basin-sorumlusu-ulrika-karlsson/": "2026-08-29",
    f"{BASE_URL}/blog/isvec-pedofili-ile-mucadele-kimyasal-hadim-edim-onerisi/": "2026-08-28",
    f"{BASE_URL}/blog/guvencesiz-istihdami-olanlar-isvecte-hastalik-parasini-daha-az-kullaniyor/": "2026-08-28",
    f"{BASE_URL}/blog/isvec-isizlik-orani-azaliyor-2026-ikinci-ceyrek/": "2026-08-28",
    f"{BASE_URL}/blog/migrationsverket-yeni-basin-sorumlusu-ulrika-karlsson-oldu/": "2026-08-28",
    f"{BASE_URL}/blog/isvec-issizlik-oranlari-ikinci-ceyrek-2026/": "2026-08-27",
    f"{BASE_URL}/blog/isvec-emeklilere-ek-vergi-kvarskatt-2026-odeme-rehberi/": "2026-08-27",
    f"{BASE_URL}/blog/migrationsverket-yeni-basin-muduru-ulrika-karlsson-atandi/": "2026-08-27",
    f"{BASE_URL}/blog/isvec-secimleri-2026-partilerin-politikalari-secmen-algisi/": "2026-08-26",
    f"{BASE_URL}/blog/isvec-guvencesiz-calisanlar-icin-hastalik-maasi-raporu-2026/": "2026-08-26",
    f"{BASE_URL}/blog/isvec-iskur-issizlik-raporu-ikinci-ceyrek-2026/": "2026-08-26",
    f"{BASE_URL}/blog/isvecte-emeklilere-kvarskatt-uyarisi-2026/": "2026-08-26",
    f"{BASE_URL}/blog/isvec-guvencesiz-istihdam-hastalik-odenegi-raporu/": "2026-08-25",
    f"{BASE_URL}/blog/isvec-emeklilerine-vergi-borcu-kvarskatt-2026/": "2026-08-25",
    f"{BASE_URL}/blog/yeni-isvec-vatandaslik-testi-basladi-istatistiklere-dikkat/": "2026-08-25",
    f"{BASE_URL}/blog/isvec-gundeminden-son-dakika-haberleri-24-agustos-2026/": "2026-08-24",
    f"{BASE_URL}/blog/isvec-2026-secimleri-liberalerna-icin-akessonun-ultimatumu/": "2026-08-24",
    f"{BASE_URL}/blog/isvec-emekli-kvarskatt-odeme-rehberi-2026/": "2026-08-24",
    f"{BASE_URL}/blog/isvec-vatandaslik-istatistikleri-migrationsverket-uyarisi/": "2026-08-24",
    f"{BASE_URL}/blog/isvec-2026-secimleri-rusya-hibrit-tehditleri-esti-uyarisi/": "2026-08-23",
    f"{BASE_URL}/blog/isvec-emeklilere-kvarskatt-uyarisi-2026/": "2026-08-23",
    f"{BASE_URL}/blog/isvec-vatandaslik-testi-bekleme-sureleri-ve-istatistikleri-migrationsverket-uyarisi/": "2026-08-23",
    f"{BASE_URL}/blog/fagersta-lise-saldirisi-detaylari-2026/": "2026-08-22",
    f"{BASE_URL}/blog/isvec-emeklilere-kvarskatt-odeme-rehberi-2026/": "2026-08-22",
    f"{BASE_URL}/blog/isvec-vatandaslik-istatistikleri-dikkatli-yorumlanmali-yeni-test-yasasi/": "2026-08-22",
    f"{BASE_URL}/blog/isvec-emekliler-icin-ek-vergi-ve-vergiden-kacinma-yollari-2026/": "2026-08-21",
    f"{BASE_URL}/blog/isvec-vatandaslik-istatistikleri-yeni-yasa-ve-sinav-etkisi/": "2026-08-21",
    f"{BASE_URL}/blog/isvec-temmuz-2026-issizlik-verileri-is-piyasasi-analizi/": "2026-08-20",
    f"{BASE_URL}/blog/isvec-kripto-para-vergi-beyannamesi-2026-yeni-duzenlemeler/": "2026-08-20",
    f"{BASE_URL}/blog/isvec-pensioner-kvarskatt-odeme-tarihleri-ve-onleme-yollari-2026/": "2026-08-20",
    f"{BASE_URL}/blog/isvec-vatandaslik-testi-bekleme-sureleri-goc-idaresi-uyarisi/": "2026-08-20",
    f"{BASE_URL}/blog/abd-icc-yaptirimlari-isvec-gocmenlik-etkileri/": "2026-08-19",
    f"{BASE_URL}/blog/isvec-kirsal-bolgeleri-gelecek-profesor-mellander-uyarilari-cozumler/": "2026-08-19",
    f"{BASE_URL}/blog/isvec-issizlik-orani-azaliyor-temmuz-2026/": "2026-08-19",
    f"{BASE_URL}/blog/isvec-kripto-para-vergi-beyani-2026-skatteverket-duyurusu/": "2026-08-19",
    f"{BASE_URL}/blog/isvec-vatandaslik-istatistikleri-yeni-yasa-sonrasi-dikkat/": "2026-08-19",
    f"{BASE_URL}/blog/isvec-faiz-artisi-beklentisi-2026/": "2026-08-18",
    f"{BASE_URL}/blog/isvec-modern-psikiyatri-hastaneleri-sd-onerisi/": "2026-08-18",
    f"{BASE_URL}/blog/isvec-issizlik-temmuz-2026-analizi/": "2026-08-18",
    f"{BASE_URL}/blog/isvec-kripto-para-vergi-beyannamesi-2026-skatteverket-duyurusu/": "2026-08-18",
    f"{BASE_URL}/blog/isvec-vatandaslik-istatistikleri-yeni-sinavlar-nedeniyle-dikkat/": "2026-08-18",
    f"{BASE_URL}/blog/isvec-adalet-sistemi-skandal-suc-isleyen-yargiclar-namndeman/": "2026-08-17",
    f"{BASE_URL}/blog/isvec-issizlik-orani-azaliyor-2026-temmuz/": "2026-08-17",
    f"{BASE_URL}/blog/isvec-kripto-para-vergi-beyani-2026-yeni-duzenlemeler/": "2026-08-17",
    f"{BASE_URL}/blog/isvec-iskur-issizlik-raporu-temmuz-2026/": "2026-08-16",
    f"{BASE_URL}/blog/isvec-kripto-vergi-beyaninda-yeni-donem-skatteverket-raporu-ve-guncel-kurallar/": "2026-08-16",
    f"{BASE_URL}/blog/isvec-secim-2026-borclanma-dususu/": "2026-08-15",
    f"{BASE_URL}/blog/isvec-issizlik-orani-azaliyor-2026-temmuz/": "2026-08-15",
    f"{BASE_URL}/blog/isvecte-kripto-para-vergilendirmesi-skatteverket-2026/": "2026-08-15",
    f"{BASE_URL}/blog/isvec-rus-casusluk-operasyonu-svt-detaylari/": "2026-08-14",
    f"{BASE_URL}/blog/isvec-yeni-tasarruf-komisyonu-kamu-harcamalarinda-etkinlik/": "2026-08-14",
    f"{BASE_URL}/blog/isvec-issizlik-orani-azaliyor-2026-temmuz/": "2026-08-14",
    f"{BASE_URL}/blog/isvecte-kripto-para-beyani-2026-yeni-duzenlemeler/": "2026-08-14",
    f"{BASE_URL}/blog/isvec-goc-hukuk-politikalarinda-son-gelismeler-2026/": "2026-08-13",
    f"{BASE_URL}/blog/isvec-issizlik-orani-temmuz-2026-Arbetsformedlingen/": "2026-08-13",
    f"{BASE_URL}/blog/isvec-kripto-para-vergi-beyannamesi-2026/": "2026-08-13",
    f"{BASE_URL}/blog/isvec-2026-secimleri-val-kampanyasi-svt-ozel-yayini/": "2026-08-12",
    f"{BASE_URL}/blog/isvec-gunes-tutulmasi-gozlukleri-tükendi/": "2026-08-12",
    f"{BASE_URL}/blog/anders-sandin-pensionsmyndigheten-yeni-mudur/": "2026-08-12",
    f"{BASE_URL}/blog/isvec-gida-fiyatlari-2026-sonbahar-rekor-sicakliklar/": "2026-08-11",
    f"{BASE_URL}/blog/anders-sandin-pensionsmyndigheten-yeni-bolum-baskani/": "2026-08-11",
    f"{BASE_URL}/blog/isvec-gundemi-10-agustos-gecenin-haberleri/": "2026-08-10",
    f"{BASE_URL}/blog/isvec-bogulma-kazalari-azaldi-2026-temmuz/": "2026-08-10",
    f"{BASE_URL}/blog/anders-sandin-pensionsmyndigheten-atama/": "2026-08-10",
    f"{BASE_URL}/blog/akesson-sd-secmenleri-ve-hukumet-hedefi-2026/": "2026-08-09",
    f"{BASE_URL}/blog/anders-sandin-pensionsmyndigheten-konut-ve-gelir-destegi-departmani-baskani/": "2026-08-09",
    f"{BASE_URL}/blog/bebeklerde-anne-karninda-gastroschisis-ameliyati-isvec-perspektifi/": "2026-08-08",
    f"{BASE_URL}/blog/isvec-pensionsmyndigheten-anders-sandin-atama/": "2026-08-08",
    f"{BASE_URL}/blog/kebnekaise-kaya-dusmeleri-iklim-degisikligi-tehdidi/": "2026-08-07",
    f"{BASE_URL}/blog/anders-sandin-pensionsmyndigheten-konut-gelir-destegi-muduru/": "2026-08-07",
    f"{BASE_URL}/blog/isvec-iklim-haberciligi-kutuplasma-anket-svt-2026/": "2026-08-06",
    f"{BASE_URL}/blog/isvec-halkinin-iklim-degisikligi-algisi-svt-anketi-2026/": "2026-08-06",
    f"{BASE_URL}/blog/pensionsmyndigheten-anders-sandin-yeni-gorev/": "2026-08-06",
    f"{BASE_URL}/blog/isveclilerin-yarisi-asiri-sicaklar-nedeniyle-avrupa-tatilinden-vazgeciyor/": "2026-08-05",
    f"{BASE_URL}/blog/anders-sandin-pensionsmyndigheten-yeni-mudur-2026/": "2026-08-05",
    f"{BASE_URL}/blog/isvec-2026-secim-kampanyasi-basladi-m-ve-s-farkli-konumlarda/": "2026-08-04",
    f"{BASE_URL}/blog/isvec-iklim-degisikligi-orman-yanginlari-anket-2026/": "2026-08-04",
    f"{BASE_URL}/blog/isvec-cetesi-lideri-emin-muqa-kulic-ispanyada-yakalandi/": "2026-08-03",
    f"{BASE_URL}/blog/sas-norvec-grevi-500-kabin-calisani-grevde/": "2026-08-03",
    f"{BASE_URL}/blog/isvec-enformasyon-yukumlulugu-yasasi-ilk-uc-hafta/": "2026-08-02",
    f"{BASE_URL}/blog/isvec-ceza-reformu-mangdrabatt-iptali-gecikiyor/": "2026-08-02",
    f"{BASE_URL}/blog/isvec-sosyal-sigortalar-kanunu-degisiklikleri-2026/": "2026-08-02",
    f"{BASE_URL}/blog/isvec-dodshopp-ekstrem-dalisi/": "2026-08-01",
    f"{BASE_URL}/blog/isvec-goc-tahminleri-temmuz-2026-ukrayna-calisma-vatandaslik/": "2026-07-31",
    f"{BASE_URL}/blog/isvec-tjorn-tekne-kazasi-uzman-uyarilari/": "2026-07-30",
    f"{BASE_URL}/blog/migrationsverket-temmuz-2026-goc-prognosu/": "2026-07-30",
    f"{BASE_URL}/blog/isvec-ekonomisi-guncel-durum-temmuz-2026/": "2026-07-29",
    f"{BASE_URL}/blog/isvec-norrland-siddetli-yagmur-uyarisi-smhi-2026/": "2026-07-29",
    f"{BASE_URL}/blog/isvec-gocmenlik-idaresi-temmuz-2026-tahminleri/": "2026-07-29",
    f"{BASE_URL}/blog/jonas-falk-2-5-ton-kokain-davasi-isvec-vatandaslik-tartismasi/": "2026-07-28",
    f"{BASE_URL}/blog/jonas-falk-isvec-uyusturucu-suclari-gocmenlik-etkileri/": "2026-07-28",
    f"{BASE_URL}/blog/isvec-gocmenlik-temmuz-2026-prognosu/": "2026-07-28",
    f"{BASE_URL}/blog/isvecte-orman-yangini-alarmi-smhi-kritik-uyari/": "2026-07-27",
    f"{BASE_URL}/blog/migrationsverket-temmuz-2026-goc-tahminleri/": "2026-07-27",
    f"{BASE_URL}/blog/isvec-geri-donus-yardimi-sorunu-2026/": "2026-07-26",
    f"{BASE_URL}/blog/migrationsverket-temmuz-2026-gocmenlik-tahminleri/": "2026-07-26",
    f"{BASE_URL}/blog/isvec-genc-suc-kiralik-tetikci-hizmet-olarak-suc-diamant-salihu/": "2026-07-25",
    f"{BASE_URL}/blog/isvec-temmuz-2026-gocmenlik-prognosu-ukraynali-korumasi-vatandaslik-degisiklikleri/": "2026-07-25",
    f"{BASE_URL}/blog/isvec-haziran-2026-issizlik-oranlari-guncel-analiz/": "2026-07-24",
    f"{BASE_URL}/blog/isvec-yeni-nesil-asirilik-siddet-icin-siddet/": "2026-07-24",
    f"{BASE_URL}/blog/isvec-goc-idaresi-temmuz-2026-goc-tahminleri/": "2026-07-24",
    f"{BASE_URL}/blog/isvec-yaz-sicaklari-geri-donuyor-hava-durumu-tahmini/": "2026-07-23",
    f"{BASE_URL}/blog/isvecin-onde-gelen-rusya-uzmani-martin-kragh-hayatini-kaybetti/": "2026-07-23",
    f"{BASE_URL}/blog/isvec-issizlik-oranlari-haziran-2026-prognosu/": "2026-07-23",
    f"{BASE_URL}/blog/isvec-tbe-kene-vakalarinda-rekor-artis-2026/": "2026-07-22",
    f"{BASE_URL}/blog/isvec-sosyal-guvenlik-yasasi-degisiklikleri-temmuz-2026/": "2026-07-22",
    f"{BASE_URL}/blog/isvec-issizlik-orani-haziran-2026-dususu/": "2026-07-22",
    f"{BASE_URL}/blog/iklim-degisiklikleri-ve-avrupa-sicaklari/": "2026-07-21",
    f"{BASE_URL}/blog/isvec-issizlik-orani-haziran-2026-arbeidsformedlingen-raporu/": "2026-07-21",
    f"{BASE_URL}/blog/isvec-issizlik-oranlari-2026-haziran-guncel/": "2026-07-20",
    f"{BASE_URL}/blog/isvec-ikamet-izni-vandel-sartlari-2026/": "2026-07-20",
    f"{BASE_URL}/blog/facebook-kesintisi-isvec-2026/": "2026-07-19",
    f"{BASE_URL}/blog/isvec-issizlik-raporu-haziran-2026-olumlu-gelismeler/": "2026-07-19",
    f"{BASE_URL}/blog/isvec-oturma-izni-vandel-gereksinimleri-2026/": "2026-07-19",
    f"{BASE_URL}/blog/isvec-issizlik-orani-haziran-2026/": "2026-07-18",
    f"{BASE_URL}/blog/isvec-oturma-izni-vandel-kriterleri-sikilastirildi/": "2026-07-18",
    f"{BASE_URL}/blog/isvec-iskur-isizlik-verileri-haziran-2026/": "2026-07-17",
    f"{BASE_URL}/blog/isvec-mevsimlik-calisma-izni-2026/": "2026-07-17",
    f"{BASE_URL}/blog/isvec-oturma-izni-iyi-hal-durustluk-kosullari-2026/": "2026-07-17",
    f"{BASE_URL}/blog/isvec-aile-tatilinde-beklentiler-ve-cocuklarla-iletisim-rehberi/": "2026-07-16",
    f"{BASE_URL}/blog/isvec-issizlik-orani-haziran-2026-dususte/": "2026-07-16",
    f"{BASE_URL}/blog/isvec-sezonluk-calisma-izni-2026-guncel-duyuru/": "2026-07-16",
    f"{BASE_URL}/blog/isvec-oturma-izni-skartade-krav-2026/": "2026-07-16",
    f"{BASE_URL}/blog/isvec-rezervasyon-sitesi-dolandiriciligina-dikkat-2026/": "2026-07-15",
    f"{BASE_URL}/blog/isvec-sezonluk-calisma-izni-2026-guncel-duyurular-ve-kosullar/": "2026-07-15",
    f"{BASE_URL}/blog/isvec-oturma-izni-vandel-kurallari-sikilastirildi-2026/": "2026-07-15",
    f"{BASE_URL}/blog/isvec-tur-koruma-listesi-yeniden-duzenleniyor-kirpi-yilan-baligi-koruma/": "2026-07-14",
    f"{BASE_URL}/blog/avrupada-trenle-seyahat-rehberi-per-j-andersson-ipuclari/": "2026-07-14",
    f"{BASE_URL}/blog/isvec-mevsimlik-calisma-izni-2026-guncel-duyuru/": "2026-07-14",
    f"{BASE_URL}/blog/isvec-gocmenlik-vandel-sartlari-sikilastirildi/": "2026-07-14",
    f"{BASE_URL}/blog/isvec-askerlikte-kadin-katilimi-hedeflerden-uzaklandi/": "2026-07-13",
    f"{BASE_URL}/blog/isvec-varnplikti-kadinlarin-askerlik-hayali-ve-artan-rekabet/": "2026-07-13",
    f"{BASE_URL}/blog/isvec-sezonluk-calisma-izni-2026-guncel-duyuru/": "2026-07-13",
    f"{BASE_URL}/blog/isvec-oturma-izni-vandel-sartlari-sertlesti/": "2026-07-13",
    f"{BASE_URL}/blog/isvec-cocuk-genclerde-obezite-ilaclari-subvansiyon-tartismasi/": "2026-07-12",
    f"{BASE_URL}/blog/isvec-gocmenlik-hukuku-yeni-duzenlemeler-2026/": "2026-07-12",
    f"{BASE_URL}/blog/isvec-mevsimlik-calisma-izni-2026/": "2026-07-12",
    f"{BASE_URL}/blog/isvec-cocuk-obezite-ilaci-subvansiyonu/": "2026-07-11",
    f"{BASE_URL}/blog/isvec-11-temmuz-gece-haberleri-ozeti/": "2026-07-11",
    f"{BASE_URL}/blog/isvec-gocmenlik-yasasi-degisiklikleri-temmuz-2026/": "2026-07-11",
    f"{BASE_URL}/blog/isvec-mevsimlik-calisma-izinleri-2026-guncel-rehber/": "2026-07-11",
    f"{BASE_URL}/blog/bad-bunny-isvec-konseri-duygusal-kulturel-kopru/": "2026-07-10",
    f"{BASE_URL}/blog/google-pricerunner-davasi-isvec-rekabet-ihlali-dma/": "2026-07-10",
    f"{BASE_URL}/blog/isvec-gocmenlik-yasalarinda-yeni-duzenlemeler-2026/": "2026-07-10",
    f"{BASE_URL}/blog/isvec-sezonluk-calisma-izni-2026-guncel-duyuru/": "2026-07-10",
    f"{BASE_URL}/blog/sas-ceosu-air-canadaya-geciyor/": "2026-07-09",
    f"{BASE_URL}/blog/isvec-hukumetine-yonelik-tehdit-sapo-sorusturuyor/": "2026-07-09",
    f"{BASE_URL}/blog/isvec-vaxholm-feribotu-yangini-yolcu-tahliyesi/": "2026-07-08",
    f"{BASE_URL}/blog/fransa-isvec-askeri-takviye-nato-boden/": "2026-07-08",
    f"{BASE_URL}/blog/isvec-sosyal-guvenlik-yasalarinda-guncellemeler-2026/": "2026-07-08",
    f"{BASE_URL}/blog/isvec-gida-fiyatlari-dususu-devam-ediyor-haziran-2026/": "2026-07-07",
    f"{BASE_URL}/blog/isvec-yeni-vab-kurallari-okul-toplantilari-sosyal-hizmetler-egitim/": "2026-07-07",
    f"{BASE_URL}/blog/isvec-sosyal-sigorta-degisiklikleri-1-temmuz-2026/": "2026-07-07",
    f"{BASE_URL}/blog/isvec-eu-tarim-ilaci-kurallari-saglik-cevreyi-tehdit-ediyor/": "2026-07-06",
    f"{BASE_URL}/blog/isvec-yeni-vab-haklari-okul-toplantilari/": "2026-07-06",
    f"{BASE_URL}/blog/isvec-sosyal-sigorta-degisiklikleri-2026/": "2026-07-06",
    f"{BASE_URL}/blog/isvec-dijital-miras-envanteri-bouppteckning-2026-ilk-adim/": "2026-07-06",
    f"{BASE_URL}/blog/isvec-vab-haklari-yeni-duzenlemeler-2026/": "2026-07-05",
    f"{BASE_URL}/blog/isvec-sosyal-guvenlik-yasalarinda-guncellemeler-2026/": "2026-07-05",
    f"{BASE_URL}/blog/isvec-dijital-bouppteckning-ilk-adim/": "2026-07-05",
    f"{BASE_URL}/blog/isvec-tecavuz-sucuna-multeci-sinirdisi-kurallari-degisti/": "2026-07-04",
    f"{BASE_URL}/blog/isvec-vab-haklari-genisledi-okul-toplantilari-icin-yeni-imkanlar/": "2026-07-04",
    f"{BASE_URL}/blog/isvec-sosyal-guvenlik-yasasi-degisiklikleri-2026/": "2026-07-04",
    f"{BASE_URL}/blog/isvec-dijital-miras-envanteri-ilk-adim/": "2026-07-04",
    f"{BASE_URL}/blog/isvec-sl-toplu-tasima-aksakliklari-temmuz-2026/": "2026-07-03",
    f"{BASE_URL}/blog/lag-degisiklikleri-isvec-sosyal-guvenlik-2026-temmuz/": "2026-07-03",
    f"{BASE_URL}/blog/isvec-dijital-envanter-belgesi-donemi-basliyor-skatteverket-2027/": "2026-07-03",
    f"{BASE_URL}/blog/vasteras-cinayeti-karisini-olduren-adama-omur-boyu-hapis-cezasi/": "2026-07-02",
    f"{BASE_URL}/blog/isvec-vab-yeni-kurallar-2026-okul-toplantilari/": "2026-07-02",
    f"{BASE_URL}/blog/isvecte-sosyal-sigorta-sisteminde-yeni-duzenlemeler-2026/": "2026-07-02",
    f"{BASE_URL}/blog/isvec-dijital-miras-beyannamesi-yeni-yasa-2026/": "2026-07-02",
    f"{BASE_URL}/blog/eski-fra-calisani-hakkindaki-sorusturma-dustu-isvec-guvenligi/": "2026-07-01",
    f"{BASE_URL}/blog/isvec-yeni-vab-haklari-okul-toplantilari-sosyal-hizmetler-2026/": "2026-07-01",
    f"{BASE_URL}/blog/isvec-sosyal-guvenlik-yasalarinda-1-temmuz-2026-degisiklikleri/": "2026-07-01",
    f"{BASE_URL}/blog/isvec-dijital-miras-envanteri/": "2026-07-01",
    f"{BASE_URL}/blog/jonas-falk-yeniden-yargilaniyor-isvecin-en-buyuk-narkotik-davasi/": "2026-06-30",
    f"{BASE_URL}/blog/isvec-yaz-aylarinda-yaralanmalar-ve-hastalik-odenegi/": "2026-06-30",
    f"{BASE_URL}/blog/isvec-yeni-vab-okul-sosyal-hizmetler-toplantilari/": "2026-06-30",
    f"{BASE_URL}/blog/isvec-isizlik-tahmini-2026-2027-bolgesel-perspektif/": "2026-06-30",
    f"{BASE_URL}/blog/isvec-dijital-miras-envanteri-2027/": "2026-06-30",
    f"{BASE_URL}/blog/isvec-yaz-aylarinda-artan-yaralanmalar/": "2026-06-29",
    f"{BASE_URL}/blog/isvec-kripto-madencilik-vergi-denetimleri-skatteverket-2026/": "2026-06-29",
    f"{BASE_URL}/blog/isvec-goc-idarasi-siginma-istatistikleri-kisitlamasi/": "2026-06-29",
    f"{BASE_URL}/blog/isvec-hassas-bolgelerde-isvecce-dil-destegi/": "2026-06-28",
    f"{BASE_URL}/blog/isvec-iskur-issizlik-prognozu-2026-2027/": "2026-06-28",
    f"{BASE_URL}/blog/isvec-kripto-madencilik-vergi-denetimleri-2026/": "2026-06-28",
    f"{BASE_URL}/blog/migrationsverkets-almedalsveckan-2026-katilimi/": "2026-06-28",
    f"{BASE_URL}/blog/isvec-iltica-uluslararasi-koruma-istatistikleri-gecici-kisitlama/": "2026-06-28",
    f"{BASE_URL}/blog/isvec-issizlik-tahmini-2026-2027-bolgesel/": "2026-06-27",
    f"{BASE_URL}/blog/isvec-iltica-ve-siginma-istatistikleri-gecici-kisitlama-2026/": "2026-06-27",
    f"{BASE_URL}/blog/isvec-bolgesel-issizlik-tahmini-2026-2027/": "2026-06-26",
    f"{BASE_URL}/blog/isvec-kripto-madenciligi-sektorunde-vergi-denetimleri-2026/": "2026-06-26",
    f"{BASE_URL}/blog/isvec-migrationsverket-almedalen-haftasi-2026-katilimi/": "2026-06-26",
    f"{BASE_URL}/blog/isvec-iltica-ve-koruma-istatistikleri-gecici-kisitlama-2026/": "2026-06-26",
    f"{BASE_URL}/blog/isvec-islizlik-oranlari-2026-bolgesel-analiz/": "2026-06-25",
    f"{BASE_URL}/blog/skatteverket-nufus-verileri-kayit-dogrulugu-2026/": "2026-06-25",
    f"{BASE_URL}/blog/isvec-kripto-madencilik-vergi-denetimleri-2026/": "2026-06-25",
    f"{BASE_URL}/blog/migrationsverkets-almedalsveckan-2026-katilim-detaylari/": "2026-06-25",
    f"{BASE_URL}/blog/isvec-nufus-durumu-2026-skatteverket-raporu/": "2026-06-23",
    f"{BASE_URL}/blog/isvec-cocuklu-ailelerin-ekonomik-durumu-2026/": "2026-06-22",
    f"{BASE_URL}/blog/isvec-is-bulma-destekleri-2026-arbetsformedlingen-raporu/": "2026-06-22",
    f"{BASE_URL}/blog/isvec-nufus-kayitlarindaki-son-durum-skatteverket-2026-raporu/": "2026-06-22",
    f"{BASE_URL}/blog/isvec-kripto-madencilik-vergi-cezalari-skatteverket-2026/": "2026-06-22",
    f"{BASE_URL}/blog/migrationsverket-almedalsveckan-2026-goc-toplum-gelisimi/": "2026-06-22",
    f"{BASE_URL}/blog/isvec-goc-istatistikleri-gecici-kisitlama-eu-yeni-kurallar/": "2026-06-22",
    f"{BASE_URL}/blog/isvec-issizlikle-mucadelede-en-etkili-yontemler/": "2026-06-21",
    f"{BASE_URL}/blog/isvec-nufus-raporu-skatteverket-2026/": "2026-06-21",
    f"{BASE_URL}/blog/migrationsverket-yeni-hanedan-armasi-logo/": "2026-06-21",
    f"{BASE_URL}/blog/isvec-iskandinav-adalet-sistemi-oslo-suc-davasi/": "2026-06-20",
    f"{BASE_URL}/blog/isvec-yabanci-kokenli-ailelerin-ekonomik-durumunda-iyilesme-forsakringskassan-2026/": "2026-06-20",
    f"{BASE_URL}/blog/isvec-issizlik-pazari-2026-2027-tahminleri/": "2026-06-20",
    f"{BASE_URL}/blog/isvec-issizlikle-mucadele-raporu-2026/": "2026-06-20",
    f"{BASE_URL}/blog/isvec-nufus-kayitlari-skatteverket-2026-raporu/": "2026-06-20",
    f"{BASE_URL}/blog/migrationsverket-yeni-logo-armali-tasarim/": "2026-06-20",
    f"{BASE_URL}/blog/isvec-gocmen-ailelerin-ekonomik-durumu-iyilesiyor-2026/": "2026-06-19",
    f"{BASE_URL}/blog/isvec-issizlik-beklentileri-2026-2027/": "2026-06-19",
    f"{BASE_URL}/blog/isvec-is-piyasasi-raporu-issizlere-en-iyi-sonuclari-veren-stratejiler/": "2026-06-19",
    f"{BASE_URL}/blog/skatteverket-isvec-nufus-raporu-2026/": "2026-06-19",
    f"{BASE_URL}/blog/ab-ortak-goc-iltica-kurallari-isvec/": "2026-06-19",
    f"{BASE_URL}/blog/migrationsverket-yeni-logosu-heraldik-arma-2026/": "2026-06-19",
    f"{BASE_URL}/blog/isvec-midsommar-hava-durumu-2026-yagmur-uyarisi/": "2026-06-18",
    f"{BASE_URL}/blog/isvec-babalar-futbol-ebeveyn-izni-miti-forsakringskassan/": "2026-06-18",
    f"{BASE_URL}/blog/isvece-gocmen-ailerinin-ekonomik-durumu-gelisiyor-2026-forsakringskassan-raporu/": "2026-06-18",
    f"{BASE_URL}/blog/isvec-issizlik-beklentileri-2026-2027/": "2026-06-18",
    f"{BASE_URL}/blog/isvec-issizlere-is-bulma-rehberi-arbetsformedlingen-raporu-2026/": "2026-06-18",
    f"{BASE_URL}/blog/skatteverket-isvec-nufus-durum-raporu-2026/": "2026-06-18",
    f"{BASE_URL}/blog/ab-goc-ve-iltica-pakti-isvec/": "2026-06-18",
    f"{BASE_URL}/blog/migrationsverket-yeni-logo-milli-arma/": "2026-06-18",
    f"{BASE_URL}/blog/isvec-ekonomi-haziran-2026-prognozlar/": "2026-06-17",
    f"{BASE_URL}/blog/isvec-yabanci-kokenli-ailelerin-ekonomik-durumu-gelisiyor/": "2026-06-17",
    f"{BASE_URL}/blog/isvec-mayis-2026-issizlik-verileri-en-dusuk-seviye/": "2026-06-17",
    f"{BASE_URL}/blog/isvec-issizlik-beklentileri-2026-2027-arbetsformedlingen-raporu/": "2026-06-17",
    f"{BASE_URL}/blog/ab-goc-iltica-pakti-isvec-2026/": "2026-06-17",
    f"{BASE_URL}/blog/migrationsverket-yeni-logo-heraldik-armasi/": "2026-06-17",
    f"{BASE_URL}/blog/isvec-liberal-parti-yeni-secim-stratejisi-livspusselfeminism/": "2026-06-16",
    f"{BASE_URL}/blog/onumuzdeki-iki-yilda-isvec-issizlik-tahminleri/": "2026-06-16",
    f"{BASE_URL}/blog/migrationsverket-yeni-hanedan-armali-logo-detayli-rehber/": "2026-06-16",
    f"{BASE_URL}/blog/isvec-sosyal-sigorta-harcamalari-1980den-bu-yana-en-dusuk-seviyede/": "2026-06-15",
    f"{BASE_URL}/blog/isvec-babalar-ebeveyn-izni-futbol-efsanesi/": "2026-06-15",
    f"{BASE_URL}/blog/isvec-issizlik-rakamlari-mayis-2026/": "2026-06-15",
    f"{BASE_URL}/blog/isvec-2026-vergi-iadesi-ve-kvarskatt-duyurusu/": "2026-06-15",
    f"{BASE_URL}/blog/isvec-gocmenlik-vize-egitim-calisma-yeni-kurallar-haziran-2026/": "2026-06-15",
    f"{BASE_URL}/blog/isvec-eu-goc-iltica-pakti-2026/": "2026-06-15",
    f"{BASE_URL}/blog/isvec-issizlik-orani-mayis-2026-analizi/": "2026-06-14",
    f"{BASE_URL}/blog/isvec-vergi-iadesi-2026-skatteverket-duyurdu/": "2026-06-14",
    f"{BASE_URL}/blog/isvecte-yeni-gocmenlik-kurallari-2026/": "2026-06-14",
    f"{BASE_URL}/blog/eu-ortak-goc-iltica-kurallari-isvec/": "2026-06-14",
    f"{BASE_URL}/blog/isvec-kraliyet-cifti-altin-evlilik-yildonumu-kutlamalari-2026/": "2026-06-13",
    f"{BASE_URL}/blog/isvec-sosyal-guvenlik-harcamalari-1980den-bu-yana-en-dusuk-seviyede-2026/": "2026-06-13",
    f"{BASE_URL}/blog/isvec-vergi-iadesi-2026-skatteverket-duyurdu/": "2026-06-13",
    f"{BASE_URL}/blog/isvec-yeni-gocmenlik-kurallari-ogrenci-arastirmaci-gecici-koruma/": "2026-06-13",
    f"{BASE_URL}/blog/ab-ortak-goc-iltica-kurallari-yururlukte/": "2026-06-13",
    f"{BASE_URL}/blog/isvec-guvenligi-rusya-nato-testi-savunma-raporu-2026/": "2026-06-12",
    f"{BASE_URL}/blog/isvec-sosyal-sigorta-giderleri-tarihi-dususte-2025/": "2026-06-12",
    f"{BASE_URL}/blog/isvecte-babalarin-dogum-izni-ve-spor-turnuvalari-efsanesi/": "2026-06-12",
    f"{BASE_URL}/blog/isvec-mayis-2026-issizlik-rakamlari/": "2026-06-12",
    f"{BASE_URL}/blog/isvec-vergi-iadesi-2026-haziran-skatteverket/": "2026-06-12",
    f"{BASE_URL}/blog/isvec-gocmenlik-yeni-kurallar-haziran-2026/": "2026-06-12",
    f"{BASE_URL}/blog/eu-goc-ve-iltica-pakti-isvec-2026/": "2026-06-12",
    f"{BASE_URL}/blog/isvec-babalar-ebeveyn-izni-futbol-vm-efsanesi/": "2026-06-11",
    f"{BASE_URL}/blog/isvec-mayis-2026-issizlik-rakamlari-ve-istihdam-pazari-analizi/": "2026-06-11",
    f"{BASE_URL}/blog/iskec-pazar-ve-sokak-ticareti-vergi-denetimleri-2026/": "2026-06-11",
    f"{BASE_URL}/blog/isvec-vergi-iadesi-2026-haziran/": "2026-06-11",
    f"{BASE_URL}/blog/isvec-iran-lubnan-siginma-basvurusu-paus-2026/": "2026-06-11",
    f"{BASE_URL}/blog/isvec-sosyal-guvenlik-harcamalari-1980den-bu-yana-en-dusuk-seviyede/": "2026-06-10",
    f"{BASE_URL}/blog/skatteverket-pazar-piyasa-denetimleri-2026/": "2026-06-10",
    f"{BASE_URL}/blog/isvec-vergi-iadesi-2026-skatteverket-duyurusu/": "2026-06-10",
    f"{BASE_URL}/blog/isvec-anayasa-komisyonu-ku-hukumet-denetiminde-bolunme/": "2026-06-09",
    f"{BASE_URL}/blog/isvec-sosyal-guvenlik-harcamalari-son-45-yilin-en-dusuk-seviyesi/": "2026-06-09",
    f"{BASE_URL}/blog/isvec-vergi-iadesi-2026-skatteverket-duyurdu/": "2026-06-09",
    f"{BASE_URL}/blog/isvec-genc-yetiskin-oturma-izni-duzenlemesi/": "2026-06-09",
    f"{BASE_URL}/blog/sd-faktura-skandali-jimmie-festeri-vergi-kacirma-iddialari/": "2026-06-08",
    f"{BASE_URL}/blog/isvec-yurtdisi-saglik-eu-kortet-forsakringskassan-uyanigi/": "2026-06-08",
    f"{BASE_URL}/blog/isvecte-pazar-sokak-ticaretine-skatteverketten-siki-kontrol/": "2026-06-08",
    f"{BASE_URL}/blog/isvec-vergi-iadesi-2026-haziran-odeme-detaylari/": "2026-06-08",
    f"{BASE_URL}/blog/isvec-guvenlik-tehditlerinin-haklari-kisitlandi-2026/": "2026-06-08",
    f"{BASE_URL}/blog/isvec-genc-yetiskin-oturma-izni-duzenlemesi-2026/": "2026-06-08",
    f"{BASE_URL}/blog/isvec-eu-saglik-sigortasi-karti-unutmayin/": "2026-06-06",
    f"{BASE_URL}/blog/isvecte-dijital-hindersprovning-yaz-dugunleri/": "2026-06-06",
    f"{BASE_URL}/blog/isvec-pazar-esnafi-vergi-kontrolleri-2026/": "2026-06-06",
    f"{BASE_URL}/blog/isvec-guvenlik-tehditleri-icin-yeni-sinirdisi-kurallari-2026/": "2026-06-06",
    f"{BASE_URL}/blog/isvec-goc-idaresi-gencler-icin-yeni-yasa-teklifi-sonrasi-sinirdisi-islemlerini-durdurdu/": "2026-06-06",
    f"{BASE_URL}/blog/isvec-trafik-idaresi-tasarruf-uyari-2026/": "2026-06-05",
    f"{BASE_URL}/blog/isvecte-dijital-evlilik-engel-kontrolu-2026/": "2026-06-05",
    f"{BASE_URL}/blog/isvec-pazar-ve-sokak-ticareti-denetimleri-2026/": "2026-06-05",
    f"{BASE_URL}/blog/isvec-guvenlik-tehditleri-icin-yeni-hak-kisitlamalari/": "2026-06-05",
    f"{BASE_URL}/blog/isvec-genc-yetiskin-oturma-izni-yeni-duzenleme-2026/": "2026-06-05",
    f"{BASE_URL}/blog/yurtdisinda-hastalanmak-ab-saglik-sigortasi-karti/": "2026-06-04",
    f"{BASE_URL}/blog/isvecte-gencler-icin-sinirdisi-durdurma-karari-2026/": "2026-06-02",
    f"{BASE_URL}/blog/isvecte-genc-siginmacilara-oturum-izni-kolayligi-2026/": "2026-06-01",
    f"{BASE_URL}/blog/isvec-premiepension-emeklilik-fonlari-rehberi/": "2026-05-26",
    f"{BASE_URL}/blog/isvecte-turkce-avukat-ve-hukuki-yardim-rehberi/": "2026-05-24",
    f"{BASE_URL}/blog/isvecte-calisma-izni-maas-siniri-muaf-meslekler-2026/": "2026-05-24",
    f"{BASE_URL}/blog/isvec-vatandaslik-sartlari-2026/": "2026-05-23",
    f"{BASE_URL}/blog/isvec-vatandaslik-basvurusu/": "2026-05-23",
    f"{BASE_URL}/blog/isvec-vatandasligi-kac-para-ucretler/": "2026-05-23",
    f"{BASE_URL}/blog/isvec-vatandasi-ile-evlilik/": "2026-05-23",
    f"{BASE_URL}/blog/isvec-vatandasi-turkiyede-kac-gun-kalabilir/": "2026-05-23",
    f"{BASE_URL}/blog/isvec-vatandaslik-sinavi-nedir-2026/": "2026-05-22",
    f"{BASE_URL}/blog/isvec-vatandaslik-sinavi-ne-zaman-agustos-2026/": "2026-05-22",
    f"{BASE_URL}/blog/isvec-vatandaslik-sinavi-basvurusu-ve-kayit/": "2026-05-22",
    f"{BASE_URL}/blog/isvec-vatandaslik-sinavi-konulari-mufredat/": "2026-05-22",
    f"{BASE_URL}/blog/isvec-vatandaslik-sinavi-soru-sayisi-sure-format/": "2026-05-22",
    f"{BASE_URL}/blog/isvec-vatandaslik-sinavi-kimler-muaf-istisnalar/": "2026-05-22",
    f"{BASE_URL}/blog/isvec-vatandaslik-sinavina-nasil-hazirlanilir-kaynaklar/": "2026-05-22",
    f"{BASE_URL}/blog/isvec-vatandaslik-sinavi-hakkinda-sikca-sorulanlar/": "2026-05-22",
    f"{BASE_URL}/blog/isvec-vatandaslik-sinavi-pilot-uygulama-utprovningsprov/": "2026-05-22",
    f"{BASE_URL}/blog/isvec-vatandaslik-sinavi-dil-ve-isvecce-seviyesi/": "2026-05-22",
    f"{BASE_URL}/": "2026-05-06",
    f"{BASE_URL}/blog/": "2026-05-06",
    f"{BASE_URL}/blog/isvec-vatandaslik-yeni-kurallar-2026/": "2026-05-06",
    f"{BASE_URL}/blog/isvecte-doktora-arastirmaci-yeni-kurallar-2026/": "2026-05-05",
    f"{BASE_URL}/blog/isvecte-bosanma-tanima-tenfiz-rehberi/": "2026-05-06",
    f"{BASE_URL}/blog/isvecte-bosanan-kadinlar-mal-paylasimi-rehberi/": "2026-05-06",
    f"{BASE_URL}/blog/isvecte-sirket-acmak-rehberi-2026/": "2026-05-04",
    f"{BASE_URL}/blog/isvecte-sommarjobb-vergi-muafiyeti-2026/": "2026-05-21",
    f"{BASE_URL}/blog/isvecte-sommarjobb-bulma-rehberi-2026/": "2026-05-20",
}

# Collect all valid URLs
sitemap_urls = []

# Homepage
sitemap_urls.append((f"{BASE_URL}/", "1.0", "2026-05-06"))

# Blog listing page
sitemap_urls.append((f"{BASE_URL}/blog/", "0.9", "2026-05-06"))

# Static pages, tools and landing pages.
# araclar/mail-gonderim-paneli bilincli olarak disarida birakilir: herkese
# acik olsa da dahili bir yonetim panelidir, aranmasi istenmez.
STATIC_PAGES = [
    ("hizmetlerimiz", "0.8"),
    ("hukuki-yardim", "0.8"),
    ("turkce-konusan-avukat", "0.8"),
    ("araclar/isvec-maas-ve-vergi-hesaplama", "0.8"),
    ("quiz", "0.7"),
    ("hakkimizda", "0.7"),
    ("iletisim", "0.7"),
    ("isvecte-turk-urunleri", "0.6"),
]
for page, prio in STATIC_PAGES:
    page_path = os.path.join(BASE_DIR, page, "index.html")
    if os.path.exists(page_path):
        sitemap_urls.append((f"{BASE_URL}/{page}/", prio, "2026-05-01"))

# Blog posts (exclude auto-drafts and duplicates)
EXCLUDE_BLOGS = {"auto-drafts", "isvecte-vergi-sistemi-2026"}  # isvecte-vergi-sistemi-2026 is duplicate of rehberi-2026

blog_posts = []
for entry in sorted(os.listdir(blog_dir)):
    entry_path = os.path.join(blog_dir, entry)
    index_path = os.path.join(entry_path, "index.html")
    if not (os.path.isdir(entry_path) and entry not in EXCLUDE_BLOGS
            and os.path.exists(index_path)):
        continue

    # Yonlendirme saplamalari sitemap'e girmez: noindex'tirler ve hedefleri
    # zaten listede yer alir.
    with open(index_path, 'r', encoding='utf-8') as _f:
        _head = _f.read(1200)
    if 'http-equiv="refresh"' in _head and 'Yönlendiriliyor' in _head:
        continue

    if True:
        url = f"{BASE_URL}/blog/{entry}/"
        last_mod = DATE_MAP.get(url, "2026-05-01")
        priority = get_priority(url)
        blog_posts.append((url, priority, last_mod))

# Sort by date descending (newest first)
blog_posts.sort(key=lambda x: x[2], reverse=True)
sitemap_urls.extend(blog_posts)

# Generate XML
xml_lines = ['<?xml version="1.0" encoding="UTF-8"?>']
xml_lines.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')

for url, priority, lastmod in sitemap_urls:
    xml_lines.append('    <url>')
    xml_lines.append(f'        <loc>{url}</loc>')
    xml_lines.append(f'        <lastmod>{lastmod}</lastmod>')
    xml_lines.append(f'        <priority>{priority}</priority>')
    xml_lines.append('    </url>')

xml_lines.append('</urlset>')

sitemap_content = '\n'.join(xml_lines) + '\n'
sitemap_path = os.path.join(BASE_DIR, "sitemap.xml")
with open(sitemap_path, 'w', encoding='utf-8') as f:
    f.write(sitemap_content)

print(f"  Sitemap rebuilt with {len(sitemap_urls)} URLs")
print(f"  Saved to: {sitemap_path}")

# ─────────────────────────────────────────────
# 5. ADD REDIRECT for duplicate isvecte-vergi-sistemi-2026
# ─────────────────────────────────────────────
print("\n=== STEP 4: Adding redirect for duplicate blog ===")
dup_dir = os.path.join(BASE_DIR, "blog", "isvecte-vergi-sistemi-2026")
if os.path.exists(dup_dir):
    redirect_html = """<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="robots" content="noindex, nofollow">
    <meta http-equiv="refresh" content="0; url=https://isvecenasilgelinir.com/blog/isvecte-vergi-sistemi-rehberi-2026/">
    <link rel="canonical" href="https://isvecenasilgelinir.com/blog/isvecte-vergi-sistemi-rehberi-2026/">
    <title>Yönlendiriliyor...</title>
</head>
<body>
    <script>window.location.replace("https://isvecenasilgelinir.com/blog/isvecte-vergi-sistemi-rehberi-2026/");</script>
</body>
</html>"""
    dup_index = os.path.join(dup_dir, "index.html")
    with open(dup_index, 'w', encoding='utf-8') as f:
        f.write(redirect_html)
    print(f"  Redirect added: isvecte-vergi-sistemi-2026 → isvecte-vergi-sistemi-rehberi-2026")

print("\n✅ All SEO fixes complete!")
print("\nSummary:")
print(f"  - Canonical tags added/fixed: {len(URL_MAP)} files")
print(f"  - Sitemap rebuilt: {len(sitemap_urls)} valid URLs")
print(f"  - Duplicate redirect: isvecte-vergi-sistemi-2026 fixed")
print(f"  - auto-drafts: noindex protected")
