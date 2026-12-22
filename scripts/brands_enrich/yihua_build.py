import sys,json,re
sys.path.insert(0,'/var/www/ls.radio-shop.com.ua/scripts/brands_enrich')
from yihua_catalog import load
from dealer_extract import EX
B='/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
R=load()
cards={r[0]:r[3] for r in json.load(open(B+'emt_brand_cards.json'))['YIHUA']}
rest=set(open(B+'match/YIHUA_rest.txt').read().split())
T,F=True,False
# pid: (primary idx, [alt idx], exact, why, row)
A={
'7788577':(136,[],T,'title "Yihua-3005D-II Dual Adjustable DC power Supply (30V 5A)"'),
'7807495':(116,[],T,'oomipood SKU YIHUA C210-SI, title C210-SI'),
'7807492':(117,[],T,'oomipood SKU YIHUA C245-SI (title is a bent cone 1.0mm C245 tip)'),
'7807494':(113,[],T,'oomipood SKU YIHUA C210-I'),
'7807496':(120,[],T,'oomipood SKU YIHUA C210-K'),
'7807491':(114,[],T,'oomipood SKU YIHUA C245-I (title: cone 1.0mm C245 tip)'),
'895856':(79,[],T,'oomipood SKU YIHUA 900M 1.6D; Yihua names the series 900M-T, dealer writes 900M-1.6D'),
'895858':(87,[],T,'oomipood SKU YIHUA 900M I; Yihua names the series 900M-T, dealer writes 900M-I'),
'895855':(83,[],T,'oomipood SKU YIHUA 900M 3C; dealer writes 900M-3C'),
'895857':(86,[],T,'oomipood SKU YIHUA 900M B; dealer writes 900M-B'),
'895854':(89,[],T,'oomipood SKU YIHUA 900M K; dealer writes 900M-K'),
'895864':(8,[],T,'botland title "Black type 900M-T-I soldering tip for ... Yihua"'),
'895859':(85,[190],T,'oomipood "900M soldering tips set 5pcs: I B K 3C 2.4D"; makerlab "900M-T series Tips - Sets of 5"'),
'7790447':(77,[],T,'oomipood "Yihua 900M Soldering Iron Tips Set 10pcs"'),
'7790443':(4,[],T,'botland title "Yihua 852D+ 2-in-1 ... compressor - 600W" (our card: diaphragm pump = compressor)'),
'895797':(4,[],F,'botland 852D+ is the compressor version; our card is the brushless (бесщеточный) fan version, not stated on the page'),
'869601':(26,[],T,'botland title "Yihua 878D 2-in-1 ... 700W"'),
'895804':(3,[141,105],T,'botland title "Yihua 995D+ ... 720W"; makerlab "995D+ Hot Air Rework Station 2 in 1"; oomipood SKU YIHUA 995D+'),
'901730':(17,[],T,'botland title "Yihua 936A-II soldering station with grippers - 120W" (our card max 120W)'),
'901731':(180,[42],T,'makerlab title "939D+III Soldering Station with Helping Hands and Magnifying Lens"; oomipood SKU YIHUA 939D+-III 110W'),
'7788868':(167,[],T,'makerlab title "Yihua 982 ... With C210 Handle" (page lists 40W with C210 handpiece)'),
'7807483':(167,[],T,'makerlab title "Yihua 982 ... With C210 Handle", 40W, programmable memory channels, 90-450 C'),
'7807488':(230,[54],T,'makerlab "982-V C210 Soldering Iron Station"; oomipood SKU YIHUA 982-V C210 (40W)'),
'7807489':(55,[],T,'oomipood SKU YIHUA 982-V C245, 60W (3-tip kit not confirmed on the page)'),
'902232':(177,[],T,'makerlab "938D Portable Tweezers Station", Power 120W, 200-480 C'),
'895052':(100,[],F,'oomipood 947-1 (SKU YIHUA 947-I KIT) is a soldering iron KIT 60W; our card is the iron alone'),
'7790445':(214,[],T,'makerlab title "Yihua X-4 Soldering Iron Holder"'),
'895848':(24,[],T,'botland title "Yihua 907A soldering iron for 936, 937, 803 and 738 stations"'),
'7805952':(135,[],T,'makerlab title "2009D-I Soldering Station with Hot Air Gun"'),
'895824':(14,[],T,'botland title "Yihua 8858-I portable hot air gun ... 650W"'),
'895823':(197,[],T,'makerlab title "Yihua 3005D Digital Power Supply"'),
'895818':(12,[],T,'botland title "Laboratory power supply Yihua 3010D 30V 10A"'),
'895874':(191,[63],F,'dealers sell YH-08C as a rosin flux cleaning ball; our card is brass shavings (латунная стружка) 08C - different filling, not confirmed'),
'902229':(101,[],F,'oomipood 947-II wood burning kit 122 pcs; our card variant (A) 60W cannot be matched to the kit contents'),
'895845':(64,[],T,'oomipood title "Yihua 126 PCB cleaning and soldering tool set, 6 pcs"'),
'7806549':(224,[],T,'makerlab title "Yihua 882D 2 in 1 Hot Air Rework and Soldering Iron Station", 750W'),
'902014':(2,[],T,'botland title "Yihua 898BD 2-in-1 ... 700W"'),
'7806546':(19,[151],T,'botland title "Yihua 928DT soldering station with automatic tin feeder - 65W"; makerlab 928DT High Power Soldering Station'),
'895809':(25,[],T,'botland title "Soldering station Yihua 936 - 50W"'),
'895810':(31,[],T,'botland title "Soldering station Yihua 937D - 40W" (937D+ is a separate botland product)'),
'902011':(211,[],T,'makerlab title "Yihua 950 Soldering Station 150W ..."'),
'902020':(181,[],T,'makerlab title "Yihua 947-VII 60W Soldering Iron Blue"'),
'7798753':(104,[],T,'oomipood SKU YIHUA 960-V85, title "Yihua 960-V85 Plastic repair kit"'),
'895849':(94,[],T,'oomipood SKU YIHUA 907F SPARE'),
'895850':(95,[],T,'oomipood SKU YIHUA 907I BLUE'),
'895851':(96,[],T,'oomipood SKU YIHUA 907I RED'),
'7790441':(166,[],T,'makerlab title "Yihua 8858-V"'),
'7796919':(170,[],T,'makerlab title "Yihua 926LED-III 110W Fast Heating Solder Station"'),
'7805957':(7,[189],F,'botland mat 440x310 mm has no model name T24 on the page; same size only'),
'902228':(137,[195],F,'makerlab 947-III is a soldering iron kit; our card is an engraving kit 947-III (B) with 33 tips'),
}
out={}
for pid,(i,alts,ex,why) in A.items():
    assert pid in rest,pid
    rec=R[i]; d=EX[rec['src']](rec)
    row=dict(name=cards[pid],url=rec['url'],src=rec['src'],raw=rec['raw'].replace(B,'save/brands_20261222/src/'),
      model_on_page=rec['title'],exact=ex,why=why,row='',specs=d['specs'],kit=d['kit'],features=d['features'],images=d['images'],ean=d['ean'],mpn=d['mpn'])
    if alts: row['alt']=[dict(url=R[a]['url'],src=R[a]['src'],title=R[a]['title'],raw=R[a]['raw'].replace(B,'save/brands_20261222/src/')) for a in alts]
    out[pid]=row
json.dump(out,open(B+'facts/YIHUA_dealers.json','w'),ensure_ascii=False,indent=1)
none=[p for p in rest if p not in out]
ne=sum(1 for v in out.values() if not v['exact'])
srcs={}
for v in out.values(): srcs[v['src']]=srcs.get(v['src'],0)+1
open(B+'facts/YIHUA_dealers_summary.txt','w').write('YIHUA dealers: cards in YIHUA_rest.txt %d; exact %d; not exact %d; none %d.\nSources (primary page): %s\nCrawled catalogs: botland.store (35 yihua products, search by model), oomipood.ee (94 yihua products), makerlab-electronics.com (products.json, %d yihua items). Dealer pages are thin: specs often only in prose (features).\nProblems: yihuatech.com Cloudflare-blocked; no dealer pages for lab PSU revisions 3005D-III/IV/V Pro, 305D-II/III/V, 3010D-III/IV, 1502DD, 603D/605D, black tips (except T-I), 853AA/853A, 8858/8858-II/III, 948, 908D, 1000A etc.\nNone (no page): %s\n'%(len(rest),len(out)-ne,ne,len(none),srcs,sum(1 for r in R if r["src"].startswith("make")),' '.join(sorted(none))))
print(len(out),ne,len(none)); 
for p in list(out)[:3]: v=out[p]; print(p,v['model_on_page'],len(v['specs']),len(v['images']),v['ean'],v['features'][:80])
