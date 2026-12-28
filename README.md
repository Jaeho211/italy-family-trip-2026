# 이탈리아 가족여행 2026–2027

2026년 12월 23일부터 2027년 1월 2일까지 로마·나폴리 중심 가족여행을 관리합니다. [여행수첩](https://jaeho211.github.io/italy-family-trip-2026/)은 React + TypeScript + Vite 단일 사이트이며 Markdown·GeoJSON이 콘텐츠 정본입니다.

## 개발 및 검증

Python 3.12, Node.js 22 권장. 저장소 루트에서 실행합니다.

```bash
python -m pip install -r requirements.txt
python web/scripts/prepare_preview.py --photos
python -m unittest discover -s scripts -p 'test_*.py'
npm install --prefix web
npm --prefix web run dev
```

배포와 동일한 빌드:

```bash
python web/scripts/prepare_preview.py --photos
npm --prefix web run build
python web/scripts/publish_site.py
```

`site/`에 React 앱, PWA, 정적 식당 검색 위젯, 이전 주소 호환 리다이렉트가 생성됩니다. GitHub Actions가 main push에서 같은 절차로 GitHub Pages에 배포합니다. Settings → Pages → Source는 GitHub Actions입니다.

## 콘텐츠와 구조

- `docs/*.md`: 일정·예약·체크리스트·도시별 안내·결정 정본. 확정 결론을 바꿀 때 날짜·이유를 `docs/decisions.md`에 기록합니다.
- `docs/assets/journey/meals.json`: 날짜별 식사와 독립 [식당 추천](https://jaeho211.github.io/italy-family-trip-2026/#/food) 후보 정본.
- `docs/assets/map/`: 공개 장소·식당 후보·산책로 GeoJSON/JSON 및 독립 식당 검색 위젯.
- `docs/assets/journey/`: 장소 안내 데이터와 PWA 아이콘.
- `research/`: 공식 출처·상세 근거·재확인 자료. Pages에 배포하지 않습니다.
- `scripts/trip_app.py`, `scripts/render_documents.py`: 데이터 변환·공개 문서 허용 목록.
- `web/`: React UI, 사진 및 배포 스크립트. 상세 개발 규칙은 [web/README.md](web/README.md).
- `AGENTS.md`: 저장소 작업 및 개인정보 보호 규칙.

일정 변경 시 예약 현황·체크리스트·장소 GeoJSON·사진 참조를 함께 검증합니다. 외부 조사 결과는 관련 research 기록에 출처와 확인일을 남깁니다. 공개 저장소에 가족 개인정보, 예약번호, 결제·객실·출입정보를 넣지 않습니다. 변동 가능한 운영시간·교통·예약 정보는 방문 전 공식 출처에서 재확인합니다.

설치한 PWA는 온라인 최초 열람 및 캐시 완료 후 일정·예약·상세 자료·사진을 오프라인으로 다시 열 수 있습니다. 지도 배경 타일, 외부 길찾기 및 예약 링크는 인터넷 연결이 필요합니다.
