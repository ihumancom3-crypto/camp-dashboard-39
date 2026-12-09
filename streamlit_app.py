import streamlit as st
import requests, csv, io, re
from datetime import datetime
from zoneinfo import ZoneInfo

st.set_page_config(page_title='신청 현황판',page_icon='📊',layout='wide')
def clean(x): return re.sub(r'\s+','',str(x or ''))
@st.cache_data(ttl=60, show_spinner=False)
def read_sheet(sheet_id, gid):
    response=requests.get(f'https://docs.google.com/spreadsheets/d/{sheet_id}/export',params={'format':'csv','gid':gid},timeout=20)
    response.raise_for_status()
    rows=list(csv.reader(io.StringIO(response.content.decode('utf-8-sig'))))
    index=next((i for i,r in enumerate(rows) if {'이름','명상경험','결제여부'} <= {clean(x) for x in r}),None)
    if index is None: raise ValueError('시트 항목을 찾지 못했습니다.')
    cols={clean(x):i for i,x in enumerate(rows[index]) if clean(x)}
    groups=['신규','휴면','행복반','희망반']+[f'{i}과정' for i in range(1,8)]+['미파악']
    counts={k:0 for k in groups}; total=paid=0
    def value(row,key):
        pos=cols[key]; return row[pos].strip() if pos < len(row) else ''
    for row in rows[index+1:]:
        if not value(row,'이름'): continue
        total+=1; paid+=clean(value(row,'결제여부'))=='입금'
        experience=clean(value(row,'명상경험'))
        counts[experience if experience in counts else '미파악']+=1
    return total,paid,counts
st.markdown('''<style>.block-container{max-width:1500px;padding-top:2rem}.summary{max-width:720px;margin:35px auto 0;text-align:center;color:#10263d}.total{background:#e8f2ff;border:1px solid #92bdff;border-radius:6px;padding:18px}.number{font-size:40px;font-weight:750}.title{font-size:15px;font-weight:700;margin:12px}.row{display:flex;border:1px solid #d4d9df;border-radius:6px;overflow:hidden}.tile{flex:1;padding:17px 4px;border-right:1px solid #dce1e6;font-size:14px;font-weight:650}.tile:last-child{border:0}.value{display:block;font-size:27px}.hint{font-size:13px;color:#647585;margin:14px}.subtle{font-size:13px;color:#647585}@media(max-width:500px){.tile{font-size:12px}.value{font-size:23px}}</style>''',unsafe_allow_html=True)
st.title('신청 현황판')
st.caption('구글 스프레드시트와 연동해 신청 현황을 확인합니다.')
configs=st.secrets.get('sheets',{})
if not configs:
    st.error('시트 연결 설정이 필요합니다.'); st.stop()
selected=st.selectbox('과정명/차수 필터',list(configs))
if st.button('새로고침'): read_sheet.clear()
try:
    sheet=configs[selected]; total,paid,counts=read_sheet(sheet['id'],str(sheet.get('gid','0')))
except Exception:
    st.error('시트를 불러오지 못했어요. 잠시 후 다시 시도해 주세요.'); st.stop()
keys=['행복반','희망반']+[f'{i}과정' for i in range(1,8)]
course=sum(counts[k] for k in keys)
def tile(label,n,color):return f'<div class="tile" style="background:{color}">{label}<span class="value">{n}<small style="font-size:13px"> 명</small></span></div>'
st.markdown(f'''<div class="summary"><div class="total"><b>신청자 총합</b><div class="number">{total}<small style="font-size:14px"> 명</small></div><div class="subtle">이름이 입력된 신청자만 집계합니다.</div></div><div class="title">명상경험 현황</div><div class="row">{tile('신규',counts['신규'],'#eef5ff')}{tile('휴면',counts['휴면'],'#f5f2fc')}{tile('과정생',course,'#eafafa')}{tile('미파악',counts['미파악'],'#fff9e9')}</div><div class="title">결제 현황</div><div class="row">{tile('입금완료',paid,'#effcf4')}{tile('미입금/대기',total-paid,'#fff1f2')}</div><div class="hint">집계 기준: 이름이 있는 행만 계산 · 결제 여부가 입금이면 입금완료 · 시트 수정 후 새로고침하면 최신 데이터 반영</div></div>''',unsafe_allow_html=True)
with st.expander(f'과정생 {course}명 · 클릭해서 과정별 인원 보기'):
    st.write(' / '.join(f'{k} {counts[k]}명' for k in keys))
text=(f'<{selected} 신청 현황>\n신청 총합 {total}명 / 입금 {paid}명\n신규 {counts["신규"]} / 휴면 {counts["휴면"]}\n과정생 {course} / 미파악 {counts["미파악"]}\n\n[상세 현황]\n- 총 신청자: {total}명\n- 입금 완료: {paid}명\n- 미입금/대기: {total-paid}명\n- 신규: {counts["신규"]}명\n- 휴면: {counts["휴면"]}명\n- 과정생: {course}명\n- 미파악: {counts["미파악"]}명\n\n[과정별 인원]\n'+'\n'.join(f'- {k}: {counts[k]}명' for k in keys))
st.subheader('담당자 공유용 문구')
st.text_area('복사용 문구',text,height=250)
st.download_button('TXT 다운로드',text,file_name='신청현황.txt',mime='text/plain')

