import json,re,random
S='/private/tmp/claude-501/-Users-moririn-MORI-LAB/d398e6cc-b894-40e7-a26a-ceec902d8e65/scratchpad/spots'
I={};W={}
for k,off in (('a',0),('b',284)):
    for x in json.load(open(f'{S}/input4{k}.json',encoding='utf-8')): I[x['no']+off]=x
    for x in json.load(open(f'{S}/delete4{k}.json',encoding='utf-8')): W[x['no']+off]=x['new_description'].strip()
TOK=re.compile(r'[0-9０-９][0-9０-９,，.]*|[一二三四五六七八九十百千万]+(?=[^一-鿿]|$)|[一-鿿々]{2,}|[ァ-ヶー]{3,}|[A-Za-zＡ-Ｚ]{2,}')
SUF=re.compile(r'(寺|神社|大社|宮|山|岳|川|湖|池|島|城|橋|門|滝|温泉|公園|館|院|塔|峠|渓|谷|浜|岬|湾|海|庭|園|街|宿|駅|港|台|原|崎|洞|窟|村|町|市|県|道|国|藩|宗|派)$')
CAUT=re.compile(r'(立入禁止|立入|禁止|できない|できず|不可|ない|ません|ず|のみ|限定|限り|予約|必要|要|休|閉|季節|営業|期間|時間|無料|有料|円|のうち|だけ|以外|ただし|注意|危険|通行止|終了|廃止|現在|原則|場合)')
def subseq(a,b):
    it=iter(b); return all(c in it for c in a)
def strip_head(t,spot,pref):
    for _ in range(3):
        m=re.match(r'^('+re.escape(spot)+r'は|'+re.escape(pref)+r'の)',t) if pref else re.match(r'^('+re.escape(spot)+r'は)',t)
        if m and len(m.group(0))<len(t): t=t[len(m.group(0)):]
        else: break
    return t
res={}
for n in sorted(I):
    i=I[n]; old=i['old_description'].strip(); t=W[n]
    if t==old: res[n]=('元のまま','削らず'); continue
    why=[]
    core=strip_head(t,i['spot'],i['prefecture'] or '')
    if not subseq(core,old): why.append('元の部分列でない')
    if len(core)>=len(old) and core!=old: why.append('削っていない')
    for x in TOK.findall(old):
        if (re.fullmatch(r'[0-9０-９][0-9０-９,，.]*|[一二三四五六七八九十百千万]+',x) or SUF.search(x) or re.fullmatch(r'[ァ-ヶー]{3,}',x)) and x not in t and x not in i['spot']: why.append('固有名詞・数字が落ちた '+x)
    for m in CAUT.finditer(old):
        w=m.group(0)
        if w in ('ない','ず','要','時間','現在','場合','季節','営業','円') : 
            pass
        if w not in t and w not in ('要','ず','ない','現在','場合'): why.append('否定・注意・限定が落ちた '+w)
    # ない・ず（否定）は前後ごと見る
    for w in re.findall(r'[^、。]{0,6}(?:できない|できず|ません|ない|ず)(?=[、。])',old):
        if w[-3:] not in t and w[-2:] not in t: why.append('否定が落ちた '+w)
    first=re.split(r'(?<=。)',old)[0]
    if first and first[:6] not in t: why.append('最初の文を削った')
    if not t.endswith('。'): why.append('終わりが。でない')
    if re.search(r'[がをにのでとはもへやか、]。$|、、|^[、。がをにのでと]|は、$|、。',t): why.append('途切れ')
    if re.search(r'[ぁ-ん]。$',t) and not re.search(r'(る|た|だ|い|す|ある|いる|れる|ない|く|う|ず|ん|ね|よ)。$',t): why.append('語尾')
    if len(core)<12: why.append('短すぎ')
    res[n]=('落ち','; '.join(why)) if why else ('通過','')
pas=[n for n,v in res.items() if v[0]=='通過']
from collections import Counter
print(Counter(v[0] for v in res.values()))
random.seed(12152); samp=sorted(random.sample(pas,min(50,len(pas))))
json.dump({'res':{str(k):v for k,v in res.items()},'samp':samp,'W':{str(k):v for k,v in W.items()}},open(S+'/del4.json','w',encoding='utf-8'),ensure_ascii=False)
for n in samp: print(n,'｜前:',I[n]['old_description'],'｜後:',W[n])
