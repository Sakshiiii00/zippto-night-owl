"""Typeset the audited v1.1 findings and the actual SQLite answers."""
import csv, os, textwrap
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from reportlab.lib.pagesizes import A4
W,H=A4
for fam,files in [('R',['C:/Windows/Fonts/arial.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']),('B',['C:/Windows/Fonts/arialbd.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'])]:
    fm.registerFont(TTFont(fam,next(f for f in files if Path(f).exists())))
ink='#142643'; teal='#007367'; red='#B73C32'; grey='#465C73'; pale='#EFF4F8'; white='#FFFFFF'
repo='https://github.com/Sakshiiii00/zippto-night-owl'
def read(name):
    with open(name+'.csv',encoding='utf8') as f: return list(csv.DictReader(f))
def txt(x,y,s,size=10,font='R',color=ink,align='left',maxw=515):
    s=str(s)
    while fm.stringWidth(s,font,size)>maxw: size-=.2
    c.setFillColor(HexColor(color));c.setFont(font,size)
    (c.drawString if align=='left' else c.drawRightString)(x,H-y,s)
def rect(x,y,w,h,col):
    c.setFillColor(HexColor(col));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def para(y,s,size=11,x=40,width=515,col=grey):
    for line in simpleSplit(s,'R',size,width):
        txt(x,y,line,size,'R',col)
        y+=size*1.41
    return y
def heading(y,s): txt(40,y,s,14,'B')
def start(num,label,title,subtitle):
    rect(0,0,W,7,teal)
    txt(40,39,'ZIPPTO    /    NIGHT OWL',10,'B',teal)
    txt(555,39,label.upper(),9,'B',grey,'right')
    txt(40,88,title,25,'B')
    para(115,subtitle,11)
    rect(40,792,515,1,'#DBE3EC')
    txt(40,812,'Sakshi    /    Zippto v1.1    /    28 Sep – 22 Nov 2026    /    INR',9,'R',grey)
    txt(555,812,'PILOT REVIEW      %02d'%num,9,'B',teal,'right')
def table(y,headers,rows,widths,h=25,size=10,highlight=()):
    assert sum(widths)==515
    for i,row in enumerate([headers]+rows):
        rect(40,y,515,h,ink if i==0 else ('#DCF3ED' if i in highlight else pale if i%2 else '#FAFBFD'))
        x=40
        for j,(v,w) in enumerate(zip(row,widths)):
            txt(x+7 if not j else x+w-7,y+h*.65,v,size if i else size-.4,'B' if i==0 or i in highlight else 'R',white if i==0 else ink,'left' if j==0 else 'right',w-14)
            x+=w
        y+=h
    return y
def memo():
    start(1,'CFO decision memo','End the blanket night fee waiver','Keep a paid pilot in Bengaluru. Test fewer overnight stores in Mumbai, Gurugram and Hyderabad before expanding. Prioritize changes that actually remove staffing costs.')
    rect(40,162,515,91,ink)
    for j,(a,b) in enumerate([('INR 631,513','Night contribution loss'),('29,343','Night deliveries'),('85.72%','Night buyers who repeated')]):
        x=53+j*170
        txt(x,202,a,20,'B',white)
        txt(x,228,b,9.5,'R','#C4D6E9')
    heading(293,'1    Demand falls short of the store bill')
    para(317,'Each night order earned INR 48.71 after rider and packaging costs. Keeping 16 stores open cost INR 70.23 per order, leaving a loss of INR 21.52. Day orders earned INR 97.17 each. At the current mix, a store needs about 47.2 orders a night to break even. It averaged 32.7.')
    heading(407,'2    The losses are concentrated')
    para(431,'Every city lost money at night. Bengaluru came closest to covering costs at −INR 1.77 per order. Hyderabad lost INR 52.14 and Gurugram lost INR 50.65. Together those two cities accounted for 84% of the night loss. Test consolidating their coverage first.')
    heading(519,'3    The waiver bought frequency at a cost')
    para(543,'Free delivery increased night orders per assigned user by 14.85% (95% CI 10.09% to 19.83%). Yet it reduced night contribution before store costs by INR 12.48 per assigned user. The weekly order lift fell from 36.57% to effectively zero. There was no clear daytime volume gain.')
    rect(40,620,515,139,'#E5F4EF')
    txt(54,647,'Decision rule for the next four weeks',13,'B',teal)
    para(671,'Randomize paid coverage across matched store clusters or comparable nights. Track contribution after avoidable staffing, lost daytime sales, refunds and on-time delivery. Expand only where contribution stays positive without harming service.',10.6,54,487,ink)
    para(730,'Closing a shift saves money only if staffing costs fall. Nearby stores may inherit demand. The fee experiment cannot establish the effect of closing night service.',10,54,487,grey)
    c.showPage()
def quality():
    start(2,'01    /    Data quality','From 340,249 rows to 316,981 orders','The raw file mixes sales, cancellations and later refunds. All order windows use placement time in India. The audit separates row edits from exclusions so counts reconcile.')
    table(159,['Sequential step','Rows removed','Rows left'],[
        ['Raw events, 3 Aug – 22 Nov plus refund postings','0','340,249'],
        ['Normalize timestamps and city names','0','340,249'],
        ['Remove repeated event IDs','3,702','336,547'],
        ['Exclude test events','900','335,647'],
        ['Exclude cancelled orders','8,661','326,986'],
        ['Attach refunds to original sales','10,005','316,981'],
        ['Restrict to the eight weeks since launch','143,255','173,726']],[305,103,107],24,10,[6])
    heading(383,'Time and geography')
    para(406,'All 102,224 legacy POS rows ended in Z. Adding 5 hours 30 minutes to those rows changed the day/night classification of 17,710 raw events and moved 201 across launch. The other 238,025 timestamps already used IST. Night is [00:00, 04:00).',10.6)
    para(465,'Standardizing 13 spellings changed 102,359 rows. Trim whitespace, normalize case and map BLR and Bangalore to Bengaluru, Bombay to Mumbai, Gurgaon to Gurugram, and Hyd to Hyderabad. All non-test cities match the store, customer and rider dimensions.',10.6)
    heading(535,'Why a whole-row comparison fails')
    para(557,'Only 1,133 duplicates were byte-for-byte equivalents after CSV parsing. Another 2,569 repeated the ID with different city or timestamp representations. Normalization left no conflicts. The 3,702 extras include 3,477 deliveries, 102 cancellations and 123 refunds. Of 917 raw test rows, 900 remained after deduplication.',10.5)
    heading(650,'Refunds follow the parent order')
    para(673,'All 10,005 distinct negative events matched a sale after removing the final -R. Sum their absolute GMV per parent and left join once. Using the refund clock would put 4,303 in the wrong band. All 18,921 missing delivery times were on non-deliveries. Retain the 280,899 blank promo codes and use the recorded discount. No delivery time was imputed.',10.5)
    c.showPage()
def economics():
    start(3,'02    /    Unit economics','The store shift absorbs the order surplus','The pilot delivered 173,726 orders. Night accounted for 16.89% of volume, and each night basket was about INR 100 smaller than a day basket.')
    table(154,['Average per delivered order (INR)','Night','Day'],[
    ['GMV','475.08','575.30'],['Less discount','10.84','11.73'],['Goods margin at 22%','102.13','123.99'],['Add delivery fee','11.58','15.00'],['Net revenue','113.71','138.99'],['Less rider','58.00','34.81'],['Less packaging','7.00','7.00'],['Less store shift','70.23','0.00'],['Contribution margin','−21.52','97.17']],[285,115,115],22,10,[5,9])
    para(396,'The cost sheet defines revenue as 22% × (GMV − discount) + fee. Refunds reduce net GMV. If refunded goods also reverse their 22% margin, contribution falls to −INR 24.36 at night and INR 94.88 by day. Both conventions support the same decision.',10.6)
    heading(471,'Night performance by city')
    a=sorted([r for r in read('city_band') if r['band']=='Night'],key=lambda r:-float(r['cm']))
    table(487,['City','Orders','Revenue','Store / order','Night CM','Day CM'],[
    [r['city'],f"{int(r['orders']):,}",*[f'{float(r[k]):.2f}' for k in ('revenue','fixed','cm')],next(f"{float(v['cm']):.2f}" for v in read('city_band') if v['city']==r['city'] and v['band']=='Day')] for r in a],[106,73,85,90,84,77],23,10)
    para(626,'Each city had 224 scheduled store-nights. The calendar crosses all 16 enabled stores with 56 dates and charges INR 2,300 for each of the 896 shifts, including empty ones. All had orders. Only 141 covered their cost. Total store expense was INR 2,060,800 against INR 1,429,287 of contribution before store costs.',10.5)
    para(712,'Within each store and date, divide the charge evenly across its night deliveries before slicing by hour or arm. Riders cost INR 58 at night, INR 42 at 04–05 and 22–23, and INR 34 otherwise. The city_hour.csv table gives the complete hourly calculation.',10.5)
    c.showPage()

def experiment():
    start(4,'03    /    Experiment','More orders, little change in conversion','All 42,000 customers were assigned on 28 September. Keep non-buyers at zero. The control arm paid INR 25 per night order and the treatment arm paid zero, with no observed exceptions.')
    heading(166,'Free delivery minus control over eight weeks')
    a=read('effects')
    labels=['Conversion (%)','Orders / assigned user','Orders / buyer','AOV (INR)','CM / order','CM / assigned user','Variable CM / user','Day orders / user','All-hours CM / user','All-hours variable CM / user','2+ night orders (%)']
    rows=[]
    for i,name in enumerate(labels):
        r=a[i]
        prec=3 if i in (1,2,7) else 2
        f=lambda k:format(float(r[k]),'.%df'%prec)
        rows.append([name,f('control'),f('free'),f('diff'),f('lo')+' to '+f('hi'),'<0.001' if float(r['p'])<.001 else f"{float(r['p']):.3f}"])
    table(183,['Metric','Control','Free','Effect','95% CI','p'],rows,[151,66,61,59,122,56],22,9.4,[2,7])
    para(466,'Control delivered 13,589 night orders across 20,902 assigned users. Free delivery generated 15,754 across 21,098. The 14.85% relative increase had a 95% CI of 10.09% to 19.83%. Buyer-only frequency and AOV depend on who chose to order, so the primary comparison is orders per assigned user.',10.5)
    heading(540,'How credible is the assignment?')
    para(563,'The 50:50 split test gave p = 0.339 and city mix p = 0.492. Baseline orders averaged 3.414 vs 3.408. Treatment users had signed up 2.95 days more recently (p = 0.009, standardized difference −0.026). Adjusting for signup age, prior orders, prior GMV and city with robust OLS gives +0.0968 orders per user (95% CI 0.0672 to 0.1264).',10.5)
    heading(653,'What could change the conclusion?')
    para(675,'Tests use independent users, two-sided normal approximations and 95% intervals. Ratios use user-level delta-method residuals. Effects on percentages are in percentage points. Secondary tests are exploratory. Shared staffing makes allocated CM interdependent. Variable CM removes that allocation, though congestion and spillovers could still affect both groups.',10.5)
    c.showPage()
def future():
    start(5,'04    /    Persistence and outlook','By week eight, the lift had disappeared','Weekly lift measures the percentage difference in night orders per assigned user. The control group is the baseline each week. All 42,000 users stay in the denominator.')
    rows=read('weekly')
    for i,row in enumerate(rows):
        lift=float(row['lift_pct'])
        x=56+63*i
        bar=lift*3.3
        rect(x,305-max(0,bar),36,max(abs(bar),.8),teal if i<2 else '#5273AC')
        txt(x+3,296-max(0,bar),f'{lift:.2f}%',9,'B',ink,'left',40)
        txt(x+9,325,'W'+str(i+1),10,'B',grey)
    rect(40,305,515,1,'#B7C8D8')
    para(356,'The average weekly advantage fell from 0.0252 orders per user in weeks 1–2 to 0.0077 in weeks 3–8. Comparing each user’s late and early weekly averages gives a change of −0.0176 (95% CI −0.0223 to −0.0128, p < 0.001). The week-eight estimate alone is imprecise (p = 0.994). This pattern is consistent with novelty. Other time-varying factors could also explain it.',10.5)
    heading(453,'Do night buyers also order more during the day?')
    table(470,['Day orders per user','Users','8 weeks before','8 weeks after','Change'],[
        ['Night buyers','8,968','3.454','3.439','−0.015'],['No night purchase','33,032','3.399','3.437','+0.038']],[148,75,107,106,79],23)
    para(560,'The post-launch gap was just 0.002 orders per user. Buyers self-select into night use. The randomized waiver also showed no clear day lift (+0.033, 95% CI −0.026 to 0.091). The pilot has no randomized no-night group, so the effect of opening nights remains unknown.',10.5)
    heading(630,'Planning estimate under unchanged fees and coverage')
    table(647,['Week starting','23 Nov','30 Nov','7 Dec','14 Dec','Total'],[['Night orders','3,538','3,538','3,538','3,538','14,152']],[117,78,78,78,78,86],21)
    para(710,'Using the previous week gave the lowest mean absolute error across four rolling one-week forecasts (55 vs 77.5 for two weeks, 89.1 for four and 149.7 for all prior weeks). The last four observations ranged from 3,538 to 3,637. This is a scenario, with no reliable four-week interval from eight weeks of data. Refit after a policy change.',10.2)
    c.showPage()
def ai():
    start(6,'05    /    Validation','How the analysis was checked','AI assisted with the cleaning pipeline, SQL, confidence intervals, dashboard and writing. The checks below tie the conclusions to the supplied files.')
    heading(170,'A cleaning error that changed the approach')
    para(196,'The first AI-generated city mapping handled aliases and capitalization but missed trailing spaces. A comparison with store locations failed on 20,665 raw records. The values were “bengaluru ” and “hyderabad ”. Stripping spaces before mapping fixed the mismatch. The pipeline now stops if a non-test record disagrees with its store, customer or rider.',11)
    heading(300,'Three independent checks')
    para(326,'01   Deduplication. Compare all fields after reconciling city and IST. An ID cannot be collapsed if those fields still disagree. Adding 3,702 repeated IDs, 900 tests, 8,661 cancellations and 10,005 refund events back to 316,981 deliveries recovers all 340,249 raw rows.',10.8)
    para(396,'02   Margin. SQL subtracts the entire store calendar at once. Python assigns charges separately to each order by store and date. Both give −INR 21.52 per night delivery. Including the 22% goods margin reversal on refunds makes the loss larger.',10.8)
    para(465,'03   Experiment. SQLite left joins all assigned customers to night orders. A separate Python aggregation restores missing customers with zeros. Both yield 0.746706 vs 0.650129 orders per assigned user. The per-buyer averages, 3.47 vs 3.07, answer a different question.',10.8)
    heading(552,'Using the dashboard')
    para(577,'Choose a city, store, hour band, week or assignment. Select a week or table row for a narrower view. Repeat buyers are recalculated for each slice. The chat uses explicit rules and aggregate tables. It supports named cities, weeks, groups, metrics, lift and forecast questions. It cannot infer causality or run arbitrary SQL.',10.8)
    rect(40,667,515,90,pale)
    txt(55,692,'Reproduce the findings',12,'B',teal)
    para(714,'The next two pages pair the 12 answers with executable SQLite queries. The repository includes the build scripts, detailed results, dashboard and a one-page memo.',10.4,55,480)
    c.linkURL(repo,(40,H-757,555,H-667),relative=0)
    c.showPage()
def appendix():
    questions=read('answers')
    for section in range(2):
        start(7+section,'Appendix    /    SQLite','Business questions '+['1–6','7–12'][section],'Run against data/zippto.sqlite after build.py. The launch view includes all delivered orders from 28 September. Monetary values are in INR.')
        y=158
        for row in questions[6*section:6*(section+1)]:
            title,answer,sql=row.values()
            rect(40,y,515,20,pale)
            txt(47,y+14,title,10.5,'B')
            y+=35
            for line in simpleSplit(answer.replace('_',' ').replace('=',' '),'B',9.2,501):
                txt(47,y,line,9.2,'B',teal)
                y+=12
            y+=2
            for line in textwrap.wrap(' '.join(sql.split()),width=94,break_long_words=False):
                txt(47,y,line,8.8,'Courier',grey,maxw=502)
                y+=11.4
            y+=13
        print('Appendix bottom',y)
        assert y<800
        c.showPage()
for filename,parts in [('CFO_Memo.pdf',[memo]),('Report.pdf',[memo,quality,economics,experiment,future,ai,appendix])]:
    c=Canvas(filename,pagesize=A4)
    c.setTitle('Zippto Night Owl | '+('CFO memo' if len(parts)==1 else 'Pilot review'))
    c.setAuthor('Sakshi')
    for func in parts: func()
    c.save()

