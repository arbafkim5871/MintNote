# Memo - Python 데스크톱 텍스트 에디터

Windows에서 **표준 라이브러리만** 사용하여 동작하는 가벼운 데스크톱 텍스트 에디터입니다.

## 폴더 구조

```text
Memo/
├── main.py                  # 실행 진입점
├── editor/
│   ├── __init__.py
│   ├── config.py            # 테마(#C0DCC0 기본), 폰트 폴백, 노벨피아 제외 문자 상수, JSON 설정
│   ├── encoding_utils.py    # UTF-8/UTF-8(BOM)/CP949 자동 감지, 엄격한 EUC-KR 호환 검사
│   ├── text_utils.py        # 공백/빈 행 정리 도구, 글자 수 카운터(노벨피아식 포함)
│   ├── line_numbers.py      # 자동 줄 바꿈(dlineinfo) 동기화 행번호 캔버스
│   ├── dialogs.py           # 찾기/바꾸기, 환경 설정, 인코딩 호환성 경고 다이얼로그
│   ├── tab_editor.py        # 탭별 독립 상태(본문, 경로, 인코딩, 미저장 표시 *)
│   └── app.py               # 메인 윈도우, 메뉴, 단축키, 하단 상태바
├── samples/
│   ├── sample_utf8.txt      # UTF-8 샘플 파일
│   └── sample_cp949.txt     # CP949 확장 한글(엄격한 EUC-KR 경고 테스트용)
└── tests/
    └── test_editor.py       # 핵심 기능 및 GUI 스모크 테스트
```

## 필요한 패키지

- **Python 3.10 이상** (Windows 기본 설치 시 `tkinter` 포함)
- 외부 패키지 설치 **불필요** (모두 표준 라이브러리 사용: `tkinter`, `re`, `json`, `codecs`, `pathlib`, `dataclasses`, `datetime`)

## 실행 방법

```powershell
cd d:\LLM\Antigravity\Memo
python main.py
```

## 검증 테스트 실행

```powershell
cd d:\LLM\Antigravity\Memo
python -m unittest discover -s tests -v
```

## 주요 단축키

| 단축키 | 기능 |
| --- | --- |
| `Ctrl+N` / `Ctrl+O` / `Ctrl+S` | 새 탭 / 열기 / 저장 |
| `Ctrl+Shift+S` / `Ctrl+W` | 다른 이름으로 저장 / 탭 닫기 |
| `Ctrl+Z` / `Ctrl+Y` | 실행 취소 / 다시 실행 |
| `Ctrl+F` / `Ctrl+H` | 찾기 및 바꾸기 |
| `F5` | 현재 날짜/시간 삽입 |
| `Ctrl+Shift+T` | 각 줄 앞뒤 공백 제거 |
| `Ctrl+Shift+B` | 연속 빈 행 병합 (1줄로) |
| `Ctrl+Shift+R` | 모든 빈 행 제거 |
