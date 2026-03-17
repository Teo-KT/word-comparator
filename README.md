# 워드 문서 비교기 (Word Document Comparator)

두 개의 워드(.docx) 문서를 비교하여, **삭제된 부분은 취소선**으로, **새로 추가된 부분은 색상(기본 파란색)**으로 표시한 비교본을 자동 생성하는 윈도우 데스크톱 프로그램입니다.

워드의 "변경 내용 추적" 기능 없이, 개별 두 개의 파일을 직접 비교합니다.

## 주요 기능

- **단어 단위 비교**: 단락을 정렬한 뒤, 단어 단위로 삭제/추가/수정을 감지합니다
- **서식 완벽 보존**: 폰트, 글씨 크기, 줄간격, 볼드, 이탤릭, 정렬 등 원본 서식이 그대로 유지됩니다
- **표/그림 보존**: 수정본의 표와 그림이 깨지지 않고 그대로 유지됩니다
- **삭제 표시 옵션**: 취소선으로 표시하거나, 아예 삭제하여 비교본에서 제거할 수 있습니다
- **색상 사용자 지정**: 삭제/추가 텍스트의 색상을 자유롭게 변경할 수 있습니다
- **단일 exe 배포**: Python 설치 없이 윈도우에서 바로 실행 가능합니다

## 스크린샷

### 프로그램 화면

![프로그램 화면](docs/screenshot_gui.png)

### 비교 결과 예시

비교본에서 실제로 표시되는 형태입니다:

> Hypothesis 1. Leader humor is negatively ~~associated~~ <span style="color:blue">**related**</span> ~~with~~ <span style="color:blue">**to**</span> ~~followers'~~ <span style="color:blue">**employees'**</span> quiet quitting.

- ~~취소선~~: 원본에서 삭제된 텍스트
- <span style="color:blue">**파란색**</span>: 수정본에서 새로 추가된 텍스트
- 일반 텍스트: 변경되지 않은 부분

## 설치 및 실행

### exe 파일로 실행 (권장)

1. [Releases](https://github.com/) 페이지에서 `WordComparator.exe`를 다운로드합니다
2. 더블클릭하여 실행합니다 (Python 설치 불필요)

> Windows SmartScreen 경고가 나타나면 "추가 정보" → "실행"을 클릭합니다.

### Python으로 직접 실행

```bash
# 저장소 클론
git clone https://github.com/YOUR_USERNAME/word-comparator.git
cd word-comparator

# 의존성 설치
pip install -r requirements.txt

# 실행
python main.py
```

### exe 직접 빌드

```bash
pip install pyinstaller
pyinstaller build.spec
```

빌드 결과물: `dist/WordComparator.exe`

## 사용 방법

1. **원본 선택**: 비교 기준이 되는 원본 .docx 파일을 선택합니다
2. **수정본 선택**: 수정된 .docx 파일을 선택합니다
3. **저장 경로**: 비교본이 저장될 위치를 지정합니다 (기본: `원본파일명_비교본.docx`)
4. **표시 옵션 설정** (선택사항):
   - 삭제된 부분: "취소선으로 표시" 또는 "완전 삭제" 중 선택
   - 삭제 텍스트 색상: 없음, 빨간색, 회색, 사용자 지정
   - 추가 텍스트 색상: 파란색, 빨간색, 초록색, 보라색, 주황색, 사용자 지정
5. **비교 및 저장** 버튼을 클릭합니다

## 표시 옵션

### 삭제된 부분

| 옵션 | 설명 |
|------|------|
| 취소선으로 표시 | 삭제된 텍스트를 ~~취소선~~으로 보여줍니다 |
| 완전 삭제 | 삭제된 텍스트를 비교본에 포함하지 않습니다 |
| 색상 변경 | 취소선과 함께 빨간색/회색 등으로 색상도 변경할 수 있습니다 |

### 추가된 부분

| 색상 | 코드 |
|------|------|
| 파란색 (기본) | `#0000FF` |
| 빨간색 | `#FF0000` |
| 초록색 | `#008000` |
| 보라색 | `#800080` |
| 주황색 | `#FF6600` |
| 사용자 지정 | 색상 선택기에서 자유롭게 선택 |

## 프로젝트 구조

```
word_comparison/
├── main.py                  # 진입점
├── gui/
│   ├── __init__.py
│   └── main_window.py       # Tkinter GUI (파일 선택, 옵션, 실행)
├── core/
│   ├── __init__.py
│   ├── comparer.py           # 단락 정렬 (DP) + 단어 단위 diff
│   ├── docx_builder.py       # 비교본 .docx 생성 (XML 직접 조작)
│   └── docx_parser.py        # 문서 로드 유틸리티
├── docs/
│   └── screenshot_gui.png    # GUI 스크린샷
├── requirements.txt
├── build.spec                # PyInstaller 빌드 스펙
└── README.md
```

## 기술 스택

| 항목 | 기술 |
|------|------|
| 언어 | Python 3.10+ |
| 워드 처리 | python-docx + lxml (XML 직접 조작) |
| 비교 알고리즘 | difflib.SequenceMatcher + DP 기반 단락 정렬 |
| GUI | Tkinter |
| 패키징 | PyInstaller (단일 exe) |

## 동작 원리

```
원본.docx ──┐
            ├── 단락 정렬 (DP) ──→ 단어 단위 diff ──→ 비교본.docx
수정본.docx ┘
```

1. **수정본 docx 패키지를 기반으로 사용**: 수정본의 .docx 파일을 그대로 복사하여 기반 문서로 사용합니다. 이렇게 하면 표, 그림, 스타일, 관계(rId) 등이 완벽히 보존됩니다.
2. **단락 정렬 (DP 알고리즘)**: 원본과 수정본의 단락을 유사도 기반 동적 프로그래밍으로 정렬합니다. 단락이 추가/삭제/수정된 경우를 모두 감지합니다.
3. **단어 단위 diff**: 정렬된 단락 쌍에 대해 `SequenceMatcher`로 단어 단위 변경 사항을 감지합니다.
4. **XML 직접 조작**: `python-docx`의 고수준 API 대신 `lxml`로 XML을 직접 조작하여 서식(rPr)을 정확히 보존합니다. 삭제된 텍스트에는 `w:strike`를, 추가된 텍스트에는 `w:color`를 적용합니다.

## 제한 사항

- **표(Table)**: 수정본의 표를 그대로 복사합니다. 표 내부 셀 단위 diff는 지원하지 않습니다.
- **그림/차트**: 수정본의 그림이 그대로 유지됩니다. 그림 자체의 비교는 하지 않습니다.
- **처리 시간**: 200~300 단락 규모의 문서 기준 약 10초 내외입니다.

## 라이선스

MIT License
