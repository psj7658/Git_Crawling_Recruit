# 데이터분석 채용공고 수집 대시보드
import streamlit as st
import pandas as pd
import requests
from bs4 import BeautifulSoup
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import plotly.express as px

# 페이지 설정
st.set_page_config(
    page_title="데이터분석 채용공고 수집",
    page_icon="📊",
    layout="wide"
)

# 제목
st.title("Streamlit 화면 구성 및 동작")
st.markdown("---")

# 지침 표시
st.markdown("""
**지침:**
1. 컬럼 이름 정확하게 확인해주세요
2. 컬럼 순서 정확하게 확인해주세요  
3. 수집된 정보 데이터에 대한 별도의 정렬 순서는 없습니다.
4. 별도의 지정된 색상은 없으나, 다른 범주의 데이터는 색상이 다르게 설정되어야 합니다.
""")


# 크롤링 함수들
def setup_driver():
    """Chrome 웹드라이버 설정"""
    chrome_options = Options()
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    chrome_options.add_argument("--headless")  # 백그라운드 실행
    
    # User-Agent 설정 (봇 탐지 방지)
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    driver = webdriver.Chrome(options=chrome_options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    return driver

def crawl_saramin():
    """사람인 크롤링 함수"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    job_listings = []
    url = "https://www.saramin.co.kr/zf_user/search?search_area=main&search_done=y&search_optional_item=n&searchType=search&searchword=%EB%8D%B0%EC%9D%B4%ED%84%B0%EB%B6%84%EC%84%9D"
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        job_items = soup.find_all('div', class_='item_recruit')
        
        for item in job_items:
            job_info = {}
            
            try:
                # Site
                job_info['Site'] = 'Saramin'
                
                # 회사명
                company_elem = item.find('strong', class_='corp_name')
                if company_elem:
                    company_link = company_elem.find('a')
                    job_info['Col_Company'] = company_link.get_text(strip=True) if company_link else company_elem.get_text(strip=True)
                else:
                    job_info['Col_Company'] = 'N/A'
                
                # 채용공고 제목
                title_elem = item.find('h2', class_='job_tit')
                if title_elem:
                    title_link = title_elem.find('a', class_='data_layer')
                    if title_link:
                        job_info['Col_Recruit'] = title_link.get_text(strip=True)
                    else:
                        job_info['Col_Recruit'] = title_elem.get_text(strip=True)
                else:
                    job_info['Col_Recruit'] = 'N/A'
                
                # 상세 조건
                detail_parts = []
                location_elem = item.find('div', class_='job_condition')
                if location_elem:
                    location_spans = location_elem.find_all('span')
                    if location_spans:
                        first_span = location_spans[0]
                        location_links = first_span.find_all('a')
                        if location_links:
                            locations = [link.get_text(strip=True) for link in location_links]
                            detail_parts.append(f"[{', '.join(locations)}]")
                        else:
                            detail_parts.append(f"[{first_span.get_text(strip=True)}]")
                
                job_condition = item.find('div', class_='job_condition')
                if job_condition:
                    spans = job_condition.find_all('span')
                    for span in spans:
                        text = span.get_text(strip=True)
                        if any(keyword in text for keyword in ['신입', '경력', '대졸', '고졸', '학력무관', '정규직', '계약직', '인턴직', '교육생']):
                            detail_parts.append(text)
                
                job_info['Col_detail'] = ', '.join(detail_parts) if detail_parts else 'N/A'
                
                # 링크
                title_elem = item.find('h2', class_='job_tit')
                if title_elem:
                    title_link = title_elem.find('a', class_='data_layer')
                    if title_link:
                        href = title_link.get('href', '')
                        job_info['Col_url'] = 'https://www.saramin.co.kr' + href if not href.startswith('http') else href
                    else:
                        job_info['Col_url'] = 'N/A'
                else:
                    job_info['Col_url'] = 'N/A'
                
                job_listings.append(job_info)
                
            except Exception as e:
                continue
        
        time.sleep(1)
        
    except requests.RequestException as e:
        st.error(f"사람인 크롤링 오류: {e}")
    
    return job_listings

def crawl_jobkorea():
    """잡코리아 크롤링 함수"""
    driver = setup_driver()
    wait = WebDriverWait(driver, 15)
    job_data = []
    seen_links = set()
    
    try:
        url = "https://www.jobkorea.co.kr/Search/?stext=%EB%8D%B0%EC%9D%B4%ED%84%B0%EB%B6%84%EC%84%9D"
        driver.get(url)
        time.sleep(5)
        
        wait.until(EC.presence_of_element_located((By.XPATH, "//a[contains(@href, 'Recruit/GI_Read')]")))
        
        job_links = driver.find_elements(By.XPATH, "//a[contains(@href, 'Recruit/GI_Read')]")
        
        unique_links = []
        for link in job_links:
            href = link.get_attribute('href')
            if href and href not in seen_links:
                seen_links.add(href)
                unique_links.append(link)
        
        for link in unique_links:
            try:
                job_info = {}
                job_info['Site'] = 'JobKorea'
                
                container = link.find_element(By.XPATH, "./ancestor::div[contains(@class, 'Flex_gap_space28__i0l0hl2a')][1]")
                
                # 회사명
                try:
                    company_element = container.find_element(By.CSS_SELECTOR, ".Typography_variant_size16__344nw26")
                    job_info['Col_Company'] = company_element.text.strip()
                except:
                    job_info['Col_Company'] = "회사명 없음"
                
                # 제목
                try:
                    title_element = container.find_element(By.CSS_SELECTOR, ".Typography_variant_size18__344nw25")
                    job_info['Col_Recruit'] = title_element.text.strip()
                except:
                    job_info['Col_Recruit'] = "제목 없음"
                
                # 상세 조건
                detail_parts = []
                try:
                    location_spans = container.find_elements(By.CSS_SELECTOR, ".Typography_variant_size14__344nw27")
                    locations = [span.text.strip() for span in location_spans if span.text.strip()]
                    
                    location_keywords = ['서울', '경기', '인천', '부산', '대구', '광주', '대전', '울산', '세종']
                    for location in locations:
                        if any(keyword in location for keyword in location_keywords):
                            detail_parts.append(f"[{location}]")
                            break
                    
                    for location in locations:
                        if any(keyword in location for keyword in ['신입', '경력', '대졸', '고졸', '학력무관', '정규직', '계약직', '인턴직']):
                            detail_parts.append(location)
                    
                    job_info['Col_detail'] = ', '.join(detail_parts) if detail_parts else "상세 정보 없음"
                except:
                    job_info['Col_detail'] = "상세 정보 없음"
                
                job_info['Col_url'] = link.get_attribute('href')
                job_data.append(job_info)
                
            except Exception as e:
                continue
        
    except Exception as e:
        st.error(f"잡코리아 크롤링 오류: {e}")
    
    finally:
        driver.quit()
    
    return job_data

# 메인 컨텐츠
st.header("Title")
search_term = st.text_input("검색어", value="Recruit Searching", placeholder="Recruit Searching", label_visibility="collapsed")

# 데이터 수집 버튼
col1, col2, col3 = st.columns([1, 1, 1])
with col2:
    if st.button("🔄 데이터 수집 시작", type="primary"):
        with st.spinner("데이터를 수집하고 있습니다..."):
            # 사람인 크롤링
            st.info("사람인에서 데이터를 수집하고 있습니다...")
            saramin_data = crawl_saramin()
            
            # 잡코리아 크롤링
            st.info("잡코리아에서 데이터를 수집하고 있습니다...")
            jobkorea_data = crawl_jobkorea()
            
            # 데이터 통합
            all_data = saramin_data + jobkorea_data
            
            if all_data:
                # DataFrame 생성
                df = pd.DataFrame(all_data, columns=['Site', 'Col_Company', 'Col_Recruit', 'Col_detail', 'Col_url'])
                
                # 세션 상태에 저장
                st.session_state['job_data'] = df
                st.session_state['saramin_count'] = len(saramin_data)
                st.session_state['jobkorea_count'] = len(jobkorea_data)
                
                st.success(f"✅ 데이터 수집 완료! 총 {len(all_data)}개의 채용공고를 수집했습니다.")
            else:
                st.error("❌ 데이터 수집에 실패했습니다.")

st.markdown("---")
st.header("Title")
st.text_input("검색어2", value="Recruit Searching", placeholder="Recruit Searching", key="search2", label_visibility="collapsed")

# 데이터 테이블
if 'job_data' in st.session_state:
    df = st.session_state['job_data']
    
    # 첫 번째 테이블: Site, Col_Company, Col_Recruit만 표시
    display_df = df[['Site', 'Col_Company', 'Col_Recruit']].copy()
    
    # Site 컬럼 값 변경 (JobKorea -> Job_Korea)
    display_df['Site'] = display_df['Site'].replace({'JobKorea': 'Job_Korea'})
    
    # 테이블 표시 (색상 구분)
    st.dataframe(
        display_df,
        use_container_width=True,
        height=400
    )
    
    # Recruitment Ratio 테이블
    st.markdown("---")
    st.subheader("Recruitment Ratio")
    
    # 사이트별 통계
    site_counts = df['Site'].value_counts()
    total_count = len(df)
    
    ratio_data = []
    for site in site_counts.index:
        count = site_counts[site]
        ratio = (count / total_count) * 100
        site_name = 'Job_Korea' if site == 'JobKorea' else site
        ratio_data.append({
            'Site': site_name,
            'Count': count,
            'Ratio': round(ratio, 2)
        })
    
    ratio_df = pd.DataFrame(ratio_data)
    st.dataframe(ratio_df, use_container_width=True)
    
    # 파이 차트
    site_names = [name.replace('JobKorea', 'Job_Korea') for name in site_counts.index]
    fig = px.pie(
        values=site_counts.values, 
        names=site_names, 
        title="Recruitment Ratio"
    )
    st.plotly_chart(fig, use_container_width=True)

