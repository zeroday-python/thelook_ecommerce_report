# https://cafe.naver.com/jjdev/19687

import streamlit as st
from datetime import date
import json
from google.cloud import bigquery
from google.oauth2 import service_account

# -----------------------------------------------------------------
# BigQuery 인증 설정
# https://cafe.naver.com/jjdev/19686
key_json = st.secrets['gcp_service_account_json'] # JSON파일을 문자열 저장
# JSON파일 형태로 읽기
key = json.loads(key_json)
# service_account에 사용자 키값을 설정
credentials = service_account.Credentials.from_service_account_info(key)
# service_account를 사용하여 bigquery접속 인증
client = bigquery.Client(project='k-move1', credentials=credentials)
st.text(f'키 디버깅 : {client}') # 디버깅
# -----------------------------------------------------------------


# 전체 페이지 설정
st.set_page_config(layout='wide') 

# 보고서 제목 
st.title('theLook eCommere 분석 보고서')
st.caption('BigQuery 샘플 데이터를 활용한 분석 포트폴리오 예시')
st.caption('https://cafe.naver.com/jjdev/19687')

# 사이드바 항목
st.sidebar.header('보고서 메뉴')

# 사이드바에 셀렉트박스 위젯 추가
page = st.sidebar.selectbox(
    '분석 페이지 선택',
    [
        '종합 요약', '매출 분석', '상품 분석', 
        '고객 분석','구매 분석', '주문/배송 분석'
     ]
)

# 사이드바에 날짜범위 지정 입력위젯 추가
# 시작날짜 기본값 오늘년도의 1월1일
today = date.today()
start_date = st.sidebar.date_input(
    '시작일',
    value=date(today.year, 1, 1)
)
# 종료날짜 기본값 오늘날짜
end_date = st.sidebar.date_input(
    '종료일',
    value=today
)
# 시작날짜/종료날짜 유효성 검사
if start_date > end_date:
    st.error('시작일은 종료일보다 늦을 수 없습니다') # st.toast()
    st.stop()

# 빅쿼리 쿼리에 사용할 빅쿼리 매개변수 선언
psd = bigquery.ScalarQueryParameter('start_date', 'DATE', start_date) # declare start_date date default date'2026-02-01';
ped = bigquery.ScalarQueryParameter('end_date', 'DATE', end_date) # declare end_date date default date'2026-02-01';


# 변수(strat_date, end_date) 확인
st.write(start_date)
st.write(end_date)
# 변수에 따른 분석 테이블과 차트를 출력
# if else 분기(6개)
if page == '종합 요약':
    st.header(page)
    st.caption('종합 KPI')

    query1 = '''
        SELECT
            SUM(IF(status='Complete', sale_price, 0)) AS revenue, 
            COUNT(DISTINCT IF(status='Complete', order_id, null)) AS orders,
            COUNT(DISTINCT IF(status='Complete', user_id, null)) AS customers,
            COUNTIF(status = 'Returned') AS returned_items,
            COUNT(*) AS all_items
        FROM `bigquery-public-data.thelook_ecommerce.order_items`
        WHERE date(created_at) between @start_date and @end_date
    '''

    job_config = bigquery.QueryJobConfig(query_parameters=[psd, ped])

    summary = client.query(query1, job_config=job_config).to_dataframe()
    # st.dataframe(summary)

    c1, c2, c3, c4 = st.columns(4)
    # c1:revenue, c2:orders c3:customers c4:all_items
    summary_revenue = summary.loc[0, 'revenue']
    summary_orders = summary.loc[0, 'orders']
    summary_customers = summary.loc[0, 'customers']
    summary_all_items = summary.loc[0, 'all_items']
    summary_returned_items = summary.loc[0, 'returned_items']

    # st.write(summary_revenue)
    # st.write(summary_orders)
    # st.write(summary_customers)
    # st.write(summary_all_items)
    # st.write(summary_returned_items)
    c1.metric('완료된 매출총액', f'${summary_revenue:,.1f}')
    c2.metric('완료된 주문수', f'${summary_orders:,.0f}')
    c3.metric('완료된 주문 고객수', f'${summary_customers:,.0f}')
    c4.metric('전체 주문수', f'${summary_all_items:,.0f}')

    return_r = summary_returned_items / summary_all_items
    st.caption(f'반품된 상품 비율 : {round(return_r,2) * 100}%')

    st.subheader('월별 완료된 거래 건수')

    query1_2 = '''
    select 
        date_trunc(date(created_at), month) d, 
        countif(status = 'Complete') c
    from `bigquery-public-data.thelook_ecommerce.order_items`
    WHERE date(created_at) between @start_date and @end_date
    group by date_trunc(date(created_at), month)
    order by date_trunc(date(created_at), month) asc
    '''
    summary_chart = client.query(query1_2, job_config=job_config).to_dataframe()
    # 차트전에 디버깅
    # st.dataframe(summary_chart)
    st.line_chart(summary_chart, x='d', y='c')
else:
    st.header('종합 요약 외...')