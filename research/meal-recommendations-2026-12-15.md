# 날짜별 식당 추천 · 2026-12-15

## 설계

`docs/assets/journey/meals.json`에 식사 시점·기준 지역과 식당 카탈로그를 분리해 저장한다. `docs/itinerary.md`의 실제 식사 단계에 `data-meal-id`를 연결한다. 기존 135개 전체 지도 후보는 변경하지 않으며 추천 목록은 독립적으로 조사한다. 식당 지도와 추천 목록은 같은 데이터셋이 아님을 표시한다. 폼페이는 기존 지도 지원 범위 밖이므로 Google Maps 주변 검색으로 연결한다. 실시간 순위·예약·영업 여부를 제공하는 서비스가 아니다.

## 조사 범위

- 공식 안내의 식당명·지점·음식 유형에 근거해 일정 동선에 맞는 후보를 선별했다. `official`은 식당/운영자 자체 사이트, `secondary`는 지역 관광·언론·리뷰 사이트, `candidate`는 기존 지도에서 가져온 미검증 후보이다. `reason`은 공식 평가가 아니라 일정 적합성에 대한 판단이다.
- 12/24 테르미니: Mercato Centrale은 역 부근 푸드홀. La Lupa 공식 크리스마스 안내에는 24일 점심 영업(평소 12:00부터, 당일 16:00 종료)이 명시돼 있다. Alfredo 공식 사이트는 피자·파스타 가격 범위를 제공한다. 미확정 11:30 식사 시작을 전제로 모든 후보가 열려 있다고 표시하지 않는다.
- 12/24 키아이아: 이른 저녁에 포장 가능한 길거리 음식 후보를 우선한다. Brandi는 공식 일반 영업이 19:30부터라 제외했다([공식 안내](https://pizzeriabrandi.com/information/)). 특별 이브 영업과 대기는 확인되지 않았고, 해산물 파스타를 먹는 기존 선택지는 유지한다.
- 12/31 저녁: 평소 연속 영업 안내가 있는 나보나 주변 후보 중심. 연말 특별 메뉴·가격·운영은 미확인이고 무예약 외식·포장·숙소 식사 원칙을 유지한다. 신정·성탄 연휴의 실제 영업은 현장에서 확인한다.
- 가격은 공식 공개 메뉴 단가가 확인되는 경우에만 표기했다. 가족 총액·실시간 평점·대기·도보 ETA는 추정하지 않았다. 사진의 이용 허가를 확보하지 않아 신규 이미지는 사용하지 않았다.

## 출처 (2026-12-15 확인)

- Mercato Centrale Roma — 공식: [안내](https://www.mercatocentrale.com/rome/artisans/)
- La Lupa Ristorante Romano — 공식: [안내](https://www.laluparistoranteromano.it/en/restaurant-open-christmas-new-year-termini/)
- A tavola da Alfredo — 공식: [안내](https://ristorantealfredoroma.com/en/)
- Pizzeria Donna Sofia a Chiaia — 2차 자료: [안내](https://www.tripadvisor.it/Restaurant_Review-g187785-d21186737-Reviews-Pizzeria_Donna_Sofia_a_Chiaia-Naples_Province_of_Naples_Campania.html)
- Passione di Sofì — 2차 자료: [안내](https://www.gamberorosso.it/rubriche/classifiche/dove-mangiare-cuoppo-napoli/)
- Antica Pizza Fritta da Zia Esterina Sorbillo — 공식: [안내](https://www.sorbillo.it/antica-pizza-fritta-da-zia-esterina-sorbillo/)
- Gino e Toto Sorbillo — 공식: [안내](https://www.sorbillo.it/gino-sorbillo-antica-pizzeria/)
- Antica Pizzeria Di Matteo — 공식: [안내](https://anticapizzeriadimatteo.it/)
- L’Antica Pizzeria da Michele — 공식: [안내](https://www.damichele.net/sede-di-napoli/)
- Hortus Pompei — 공식: [안내](https://www.pompei-hortus.it/)
- Suisse Garden Pompei — 공식: [안내](https://www.suissepompei.it/)
- Tiberius — 공식: [안내](https://tiberiusonline.com/en/home-en/)
- Cantina e Cucina — 공식: [안내](https://cantinaecucina.it/en/homepage-english/)
- Mimì & Cocò Original — 공식: [안내](https://www.mimiecoco.com/en/mimi-coco-original-2/)
- Ristorante Virginiae — 공식: [안내](https://ristorantevirginiae.it/en/)
- Ristorante Pizzeria 4 Fiumi — 공식: [안내](https://www.ristorante-4fiumi.com/)
- Da Marcello — 공식: [안내](https://ristorantedamarcello.com/menu/)
- Ristorante Pizzeria Marcantonio — 공식: [안내](https://ristorantemarcantonio.it/menu/)
- Satiricus — 공식: [안내](https://www.satiricus.it/en/restaurant/)
- Tipica Trattoria Etrusca — 2차 자료: [안내](https://www.tripadvisor.it/Restaurant_Review-g194843-d1076174-Reviews-Tipica_Trattoria_Etrusca-Orvieto_Province_of_Terni_Umbria.html)
- La Taverna dell’Etrusco — 2차 자료: [안내](https://www.orvietoviva.com/en/la-taverna-etrusco/)
- Antica Osteria Croce — 공식: [안내](https://www.anticaosteriacroce.it/en-gb/menu)
- Cantina Belsiana — 공식: [안내](https://cantinabelsiana.com/)
- Pastificio Guerra — 2차 자료: [안내](https://secretroma.com/en/cheap-pasta-factory-war-rome-center/)
- Tonnarello Original — 공식: [안내](https://tonnarello.it/)
- Nannarella — 기존 지도 후보: [안내](https://www.google.com/maps/search/?api=1&query=Nannarella+Piazza+di+San+Calisto+Roma)
- Trapizzino Trastevere — 기존 지도 후보: [안내](https://www.google.com/maps/search/?api=1&query=Trapizzino+Piazza+Trilussa+Roma)
- La Nuova Piazzetta – Colosseo — 공식: [안내](https://www.lanuovapiazzetta.com/en/menu/)
- Ristoro della Salute — 공식: [안내](https://en.ristorantecolosseo.it/menu/)
- Suburra 1930 — 공식: [안내](https://suburra1930.it/?lang=en)

추가 참고: [Mercato Centrale 공식 위치](https://www.mercatocentrale.com/rome/), [Mimì & Cocò 공식 영업시간](https://www.mimiecoco.com/en/mimi-coco-original-2/), [Cantina e Cucina 공식 영업·무예약 방침](https://cantinaecucina.it/en/homepage-english/). 재확인 시점: 식사 당일.

## 2026-12-15 · 사진 추가

초기에는 사진을 사용하지 않았으나 사용자 요청에 따라 30개 카드에 Commons 사진을 배치한다. 실제 식당에서 찍은 사진 2종(소르빌로 본점 외관, 다 미켈레 본점 피자), 메뉴 참고 사진 9종, 기존 주변 풍경 2종을 사용한다. `web/src/meal-photos.json`에서 배치와 라이선스를 관리하고 `web/PHOTO_CREDITS.md`에 상세 출처를 기록한다. 메뉴 참고는 해당 식당의 실제 음식이 아님을 구분하며, Google Maps 사진·리뷰 링크로 개별 식당의 실제 사진을 확인할 수 있다. 사진은 로컬 다운로드 후 썸네일을 표시하며 외부 핫링크는 없다. 사진 데이터만 추가하며 기존 후보·가격·예약 계획은 그대로다.

## 2026-12-15 · 실제 식당 사진만 사용하도록 정정

이전 메뉴 참고·주변 풍경 정책을 폐기한다. 기존 소르빌로·다 미켈레 사진은 Commons 원문에서 식당 일치와 CC BY를 재확인했다. 아래 실제 식당 사진 페이지는 링크만 제공하며 사진 복제 권한으로 간주하지 않는다.

- mercato: https://www.flickr.com/photos/97639524@N08/31912789901/
- dimatteo: https://www.flickr.com/photos/miradas_compartidas/53487273636/
- cantina: https://www.flickr.com/photos/70952817@N00/52939767194
- tonnarello: https://www.turismoroma.it/en/hospitality/tonnarello
- guerra: https://www.tripadvisor.com/Restaurant_Review-g187791-d4014442-Reviews-Pastificio_Guerra-Rome_Lazio.html

나머지 후보는 기존 Google Maps의 해당 지점 사진 확인 링크를 사용한다. 모든 식당의 자체 게시 가능한 사진을 확보한 것은 아니다. 사진을 확보하지 못한 경우 일반 음식·풍경으로 대체하지 않는다.

## 2026-12-15 · 공개 식당 사진 추가

기존 Commons 2곳과 별도로 공개 웹에서 확인한 식당 사진 26곳의 원본 페이지·이미지 URL을 `web/src/meal-photos.json`에 등록했다. 재게시 권리는 미확인이고 이미지 제공 사이트가 실제 촬영 저작권자라는 의미도 아니다. Suisse Garden 및 La Taverna dell’Etrusco는 직접 사진을 확실히 연결하지 못해 원본 식당 안내 페이지를 유지한다. 배포 시 다운로드 성공 여부에 따라 표시되며 불가할 경우 원본 링크만 제공한다. 일정·식당 추천 데이터·가격은 변경하지 않는다.

## 2026-12-15 · 사진 출처 누락 2곳 보완

Suisse Garden은 [공식 사이트](https://www.suissepompei.it/)의 베란다 사진(`Ristorante_Veranda_SUISSE_POMPEI-732x1024.jpg`), La Taverna dell’Etrusco는 [Orvietoviva 식당 페이지](https://www.orvietoviva.com/en/la-taverna-etrusco/)의 식당 내부 사진(`Taverna-dell-Etrusco-Orvieto.jpg`)을 원본 이미지까지 확인했다. 기존 28곳에 더해 30곳 모두 사진 출처 등록을 완료했다. 재게시 조건과 실제 배포 파일 생성 여부는 별도 사항이다.
