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
st.caption('BigQuery 연결 설명')
st.title('https://cafe.naver.com/jjdev/19686')
st.caption('수업 소스')
st.title('https://cafe.naver.com/jjdev/19687')

st.title('theLook eCommere 분석 보고서')
st.caption('BigQuery 샘플 데이터를 활용한 분석 포트폴리오 예시')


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

#------------------------------------------

# 변수(strat_date, end_date) 확인
st.write(start_date)
st.write(end_date)
# 변수에 따른 분석 테이블과 차트를 출력
# if else 분기(6개)
if page == '종합 요약':
    st.header(page)
    st.caption('종합 KPI')

    query1 = f'''
        SELECT
            SUM(IF(status='Complete', sale_price, 0)) AS revenue, 
            COUNT(DISTINCT IF(status='Complete', order_id, null)) AS orders,
            COUNT(DISTINCT IF(status='Complete', user_id, null)) AS customers,
            COUNTIF(status = 'Returned') AS returned_items,
            COUNT(*) AS all_items
        FROM `bigquery-public-data.thelook_ecommerce.order_items`
        WHERE date(created_at) between '{start_date}' and '{end_date}'
    '''

    summary = client.query(query1).to_dataframe()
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

    query1_2 = f'''
    select 
        date_trunc(date(created_at), month) d, 
        countif(status = 'Complete') c
    from `bigquery-public-data.thelook_ecommerce.order_items`
    WHERE date(created_at) between '{start_date}' and '{end_date}'
    group by date_trunc(date(created_at), month)
    order by date_trunc(date(created_at), month) asc
    '''
    summary_chart = client.query(query1_2).to_dataframe()
    # 차트전에 디버깅
    # st.dataframe(summary_chart)
    st.line_chart(summary_chart, x='d', y='c')

elif page == '매출 분석':
    st.header('매출 분석')
    st.write('월별, 국가별 매출 분석')
    query2_1 = f'''
        SELECT 
            DATE_TRUNC(DATE(created_at), MONTH) AS month,
            SUM(sale_price) AS revenue,
            COUNT(*) AS orders
        FROM `bigquery-public-data.thelook_ecommerce.order_items`
        WHERE status='Complete' 
        AND DATE(created_at) BETWEEN '{start_date}' AND '{end_date}'
        GROUP BY DATE_TRUNC(DATE(created_at), MONTH)
        ORDER BY DATE_TRUNC(DATE(created_at), MONTH)
    '''
    # resultSet = client.query(query2_1)
    # df = resultSet.to_dataframe()
    df2_1 = client.query(query2_1).to_dataframe()
    if df2_1.empty:
        st.info('선택한 기간의 데이터가 없습니다')
    else:
        # 분석 테이블 출력, 분석 차트들 출력
        st.subheader('월별 매출 테이블')
        st.dataframe(df2_1)
        st.subheader('월별 매출 분석 차트')

    # 국가별(상위 Top 10개의 국가만 출력) 매출분석
    query2_2 = f'''
        SELECT 
            u.country AS country, 
            SUM(oi.sale_price) AS revenue,
            COUNT(*) AS orders    
        FROM `bigquery-public-data.thelook_ecommerce.order_items` oi
            JOIN `bigquery-public-data.thelook_ecommerce.users` u
            ON oi.user_id = u.id
        WHERE status='Complete' 
                AND DATE(oi.created_at) BETWEEN '{start_date}' AND '{end_date}'
        GROUP BY u.country
        ORDER BY SUM(oi.sale_price) DESC
        LIMIT 10
    '''
    df2_2 = client.query(query2_2).to_dataframe()
    if df2_2.empty:
        st.info('선택한 기간의 데이터가 없습니다')
    else:
        # 분석 테이블 출력, 분석 차트들 출력
        st.subheader('국가별 매출 테이블')
        st.dataframe(df2_2)
        st.subheader('월별 매출 분석 차트')
        st.bar_chart(df2_2, x='country', y='revenue', color='#FF0000')
        st.bar_chart(df2_2, 
                     x='country', 
                     y='orders',
                     color = '#00FF00')
# --------------------------------------------------

elif page == '상품 분석': # category, brand, department,......
    st.header('상품 분석')
    query3_1 = f'''
        SELECT 
            p.category,
            ROUND(SUM(oi.sale_price), 1) AS revenue,
            COUNT(*) AS orders
        FROM `bigquery-public-data.thelook_ecommerce.order_items` oi
                    JOIN `bigquery-public-data.thelook_ecommerce.products` p
                    ON oi.product_id = p.id
        WHERE status='Complete' 
            AND DATE(oi.created_at) BETWEEN '{start_date}' AND '{end_date}'
        GROUP BY p.category
        ORDER BY SUM(oi.sale_price) DESC
        LIMIT 10
    '''

    query3_2 = f'''
        SELECT 
            p.brand,
            ROUND(SUM(oi.sale_price), 1) AS revenue,
            COUNT(*) AS orders
        FROM `bigquery-public-data.thelook_ecommerce.order_items` oi
                    JOIN `bigquery-public-data.thelook_ecommerce.products` p
                    ON oi.product_id = p.id
        WHERE oi.status='Complete' 
            AND DATE(oi.created_at) BETWEEN '{start_date}' AND '{end_date}'
        GROUP BY p.brand
        ORDER BY SUM(oi.sale_price) DESC
        LIMIT 10
    '''

    # query3_3, query3_4, query3_5, query3_6....

elif page == '고객 분석':
    st.header('고객의 지역/연령대별 주문 분석')
    query4_1 = f'''
        SELECT 
            u.id user_id,
            oi.order_id,
            u.country, 
            u.gender,
            CASE WHEN u.age < 20 THEN '10대이하'
                WHEN u.age < 30 THEN '20대'
                WHEN u.age < 40 THEN '30대'
                WHEN u.age < 50 THEN '40대'
                ELSE '50대이상' END as age_group,
            oi.sale_price
        FROM `bigquery-public-data.thelook_ecommerce.users` u
        JOIN `bigquery-public-data.thelook_ecommerce.order_items` oi
        ON u.id = oi.user_id
        WHERE oi.status='Complete' 
        AND DATE(oi.created_at) BETWEEN '{start_date}' AND '{end_date}'
    '''
    df4 = client.query(query4_1).to_dataframe() # 고객분석 KPI에 사용될 데이터셋 원본
    st.dataframe(df4) 

    user_orders = df4.groupby('user_id')['order_id'].nunique()
    # st.dataframe(user_orders) 
    
    total_user = user_orders.count()
    # 2번이상 주문한 사용자 수
    repeat_user = (user_orders > 1).sum()
    # st.write(repeat_user)

    repeat_rate = (repeat_user / total_user) * 100
    # st.write(repeat_rate)

    st.subheader('고객 구매 분석')
    c4_1, c4_2, c4_3 = st.columns(3)
    c4_1.metric('총 구매 고객', f'{total_user:,} 명')
    c4_2.metric('2회 이상 구매 고객', f'{repeat_user:,} 명')
    c4_3.metric('재구매 비율', f'{repeat_rate:.1f} %')

    # 연령대별 분석
    user_age_group = df4.groupby('age_group')['sale_price'].sum()
    st.dataframe(user_age_group)
    # 시리즈 타입의 경우 막대차트를 그리면 인덱스가 x축, 값이 y축이 된다
    st.bar_chart(user_age_group)
    

elif page == '구매 분석':
    st.header('구매 분석')

elif page == '주문/배송 분석':
    st.header('주문/배송 분석')    
    query6_1 = f'''
        SELECT 
            DATE_DIFF(delivered_at, created_at, DAY)+1 as dday
        FROM `bigquery-public-data.thelook_ecommerce.orders`
        WHERE status = 'Complete'
        AND DATE(created_at) BETWEEN '{start_date}' AND '{end_date}'
    '''
    df6_1 = client.query(query6_1).to_dataframe()
    # st.dataframe(df6_1)
    # st.write(type(df6_1))
    c6_1, c6_2, c6_3 = st.columns(3)
    c6_1.metric('최소 배송일', f'{df6_1["dday"].min()} 일')
    c6_2.metric('최대 배송일', f'{df6_1["dday"].max()} 일')
    c6_3.metric('평균 배송일', f'{round(df6_1["dday"].mean(),1)} 일')
else:
    st.error('잘못된 선택')