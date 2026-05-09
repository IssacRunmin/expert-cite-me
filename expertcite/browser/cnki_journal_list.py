from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.common.exceptions import StaleElementReferenceException
import time
YEARS = (2019, 2020, 2021, 2022, 2023, 2024)
# extract from this:
## 电力系统自动化：[知网](http://navi.cnki.net/KNavi/JournalDetail?pcode=CJFD&pykm=DLXT)
## 中国电机工程学报：[知网](http://navi.cnki.net/KNavi/JournalDetail?pcode=CJFD&pykm=ZGDC)
## 高压电技术：[知网](https://navi.cnki.net/knavi/journals/GDYJ/detail)
## 电工技术学报：[知网](https://navi.cnki.net/knavi/journals/DGJS/detail)
## 电网技术：[知网](https://navi.cnki.net/knavi/journals/DWJS/detail) 
JOURNALS = ("DLXT", "ZGDC", "GDYJ", "DGJS", "DWJS")

# define a main() func, which will be called at the end of this file
# the main function is to open the cnki website and download the pdf, write some comments after def

def main(file_path: str):
    # open the file to write:
    with open(file_path, 'w') as f:
        # 创建一个新的浏览器实例
        driver = webdriver.Chrome()
        # define a for loop to iterate over the journals
        for journal in JOURNALS:
            f.write(f'# {journal}\n')
            driver.get(f'https://navi.cnki.net/knavi/journals/{journal}/detail')
            # define a for loop to iterate over the years
            for year in YEARS:
                f.write(f'## {year}\n')
                number_list = driver.find_element(By.ID, f"{year}_Year_Issue")
                dt_element = number_list.find_element(By.TAG_NAME, 'dt')
                dt_element.click()
                dd_element = number_list.find_element(By.TAG_NAME, 'dd')
                a_elements = dd_element.find_elements(By.TAG_NAME, 'a')
                # a_ids = [a.get_attribute('id') for a in a_elements]
                # print(a_ids)
                for a in a_elements:
                    # print(a.get_attribute('id'))
                    # print(a.text)
                    f.write(f'### {a.text}\n')
                    a.click()
                    retry_count = 0
                    while retry_count < 5:
                        try:
                            cata_elements = driver.find_element(By.ID, 'CataLogContent')
                            break
                        except StaleElementReferenceException as e:
                            retry_count += 1
                            print(f'click {a.text} failed, retry {retry_count} times')
                            time.sleep(1)
                    if retry_count == 5:
                        print(f'click {a.text} failed, skip')
                        continue
                    # the elements are in div, div, dd, ul, li, a
                    # <a class="journalshares" href="https://bar.cnki.net/bar/download/order?id=jBGETXBNdPImvx70aLAuJPYxPoFw%2Bp%2Bi0fIiSrcN6lXBoU59178nO6%2Fn2tu%2F8lRl9OEo97ZCiBA9x8JL1XYq2aly%2BcoaUbxKfbohfVkk2oIr4qya3J1MXVAeiRx5OlqslYPoaodMZpci4t%2BioHDgxcWXeH1gV3VJkIwCBFLFFDfUdUGh4At8VBYSvh%2FCUD5aKZhC4TWVTo03nthCA67YdLyJWW8YMwjlskb42MzpKTg%3D" target="_blank">
                    #     <b class="icon icon-down" title="下载"></b>
                    # </a>
                    # <p><label>正在加载数据</label></p>
                    # wait for loading, until this text is disappeared:
                    # p_element = cata_elements.find_element(By.TAG_NAME, 'p')
                    # while p_element.text == '正在加载数据':
                    #     # sleep 1 second
                    #     print('loading...')
                    #     time.sleep(1)
                    #     p_element = cata_elements.find_element(By.TAG_NAME, 'p')
                    # find all the dd
                    dd_elements = cata_elements.find_elements(By.TAG_NAME, 'dd')
                    # for each dd, find the span with class name 'name'
                    for dd in dd_elements:
                        span_element = dd.find_element(By.CLASS_NAME, 'name')
                        # it is like: <span class="name">
                        #   <a target="_blank" href="https://kns.cnki.net/kcms2/article/abstract?">基于AI技术的电网关键稳定特征智能选择方法</a>
                        # get the name and href
                        a_element = span_element.find_element(By.TAG_NAME, 'a')
                        name = a_element.text
                        href = a_element.get_attribute('href')
                        # extract the author, span with class name 'author'
                        span_element = dd.find_element(By.CLASS_NAME, 'author')
                        author = span_element.text
                        # then find another span with class name 'company'
                        # base on StaleElementReferenceException, skip it use try
                        try:
                            span_element = dd.find_element(By.CLASS_NAME, 'company')
                            page = span_element.text
                        except StaleElementReferenceException as e:
                            page = ''
                        out_str = f'- [{name}]({href}) - {author} - {page}\n'
                        f.write(out_str)
                        print(out_str)
                    # # find the li that not the class name btn-view
                    # li_elements = cata_elements.find_elements(By.TAG_NAME, 'li')
                    # # check if is not btn-view
                    # for li in li_elements:
                    #     if li.get_attribute('class') != 'btn-view':
                    #         a_element = li.find_element(By.TAG_NAME, 'a')
                            
                            
                
                
                # show_buttion = driver.
                # 找到下载按钮并点击
                # download_button = driver.find_element(By.ID, 'yq202402')
                # download_button.click()
        driver.quit()

# check if this file is run as a script
if __name__ == '__main__':
    # debug, stdout as file
    main('test.md')