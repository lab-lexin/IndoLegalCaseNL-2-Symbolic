# Current development candidates

29 source files; 27 with candidates, two without. 32 candidate analyses, 103 element spans, 397 article mentions. These counts are not extraction accuracy.

The two latest saved batches were consolidated without rerunning extraction. Original processing records are embedded in run.json. See ../source_review.md for source findings.

## Candidate details

These are rule-generated candidates, not reviewed labels or a benchmark. All candidates still need semantic and boundary review. Source-coordinate checks only establish traceability.

| Case | Candidate legal basis | Source lines | Element numbers | Flags |
| --- | --- | --- | --- | --- |
| PN Bondowoso 170/Pid.B/2012 / a1 | KUHP: 362 | 203–243 | 1, 2, 3 | later_elements_not_examined_as_stated, source_tag_differs_from_pertimbangan_hukum |
| PN Wonosari 1/Pid.B/2017 / a1 | KUHP: 362 | 207–227 | 1, 2, 3, 4 | none detected |
| PN Sukoharjo 156/Pid.B/2016 / a1 | KUHP: 362 | 116–136 | 1, 2, 3, 4 | none detected |
| PN Bale Bandung 891/Pid.B/2017 / a1 | KUHP: 362 | 107–117 | 1, 2, 3 | none detected |
| PN Sidoarjo 13/Pid.S/2017 / a1 | KUHP: 362 | 231–242 | 1, 2 | none detected |
| PN Pekalongan 267/Pid.B/2018 / a1 | KUHP: 365 ayat 1 ayat 2 ke 2 | 210–269 | 1, 2, 3, 4, 5, 6 | none detected |
| PN Blora 4/Pid.Sus/2015 / a1 | UU 15/2001: 90 | 297–331 | 1, 2 | end_boundary_needs_review |
| PN Blora 4/Pid.Sus/2015 / a2 | UU 15/2001: 91 | 332–376 | 1, 2 | none detected |
| Bale Bandung joint-citation example / a1 | KUHP: 263 ayat 1; KUHP: 55 ayat 1 ke 1 | 335–349 | 1, 2, 3, 4, 5 | continuation_kept_with_existing_analysis, source_tag_differs_from_pertimbangan_hukum |
| 8e7268b438eb580855a0fdcb51e33c5a.xml / a1 | UU 36/2009: 196 | 114–136 | unnumbered, unnumbered | unnumbered_element_heading |
| a30e74956143a4b4f5484edc223763e1.xml / a1 | UU 35/2099: 114 ayat 2; UU 36/2009: 196 | 236–323 | 1, 2, 3, 4, 5 | none detected |
| d05fc73a63fd6287cd56f693d9dbf875.xml / a1 | KUHP: 365 ayat 1 | 99–137 | 1, 2, 3, 4, 5, 6 | source_tag_differs_from_pertimbangan_hukum |
| 90d8bae309428ea5448b2129f4fb7963.xml / a1 | KUHP: 363 ayat 1 ke 5 | 124–146 | 1, 2, 3, 4 | source_tag_differs_from_pertimbangan_hukum |
| 3983178d5e7b11c9b60acfec7e59046d.xml / a1 | KUHP: 362 | 128–165 | 1, 2, 3, 4 | source_tag_differs_from_pertimbangan_hukum |
| 9a0bbb0c1a958904c3e4643ffa054863.xml / a1 |  | 90–121 | 1, 2, 3, 4, 5 | analysis_basis_unresolved, source_tag_differs_from_pertimbangan_hukum |
| 49363cdbfac6c2ae265c235ff302413f.xml / a1 | KUHP: 363 ayat 1 ke 5 | 91–108 | 1, 2, 3 | none detected |
| 5a332a7c9451f24925b70b87b3af6537.xml / a1 | KUHP: 374 | 266–313 | 1, 2, 3, 4, 5, 6 | post_conclusion_reasoning_present |
| 83cb28c53c44da2324bb18f86211be69.xml / a1 | KUHP: 355 ayat 1; KUHP: 55 ayat 1 ke 1 | 186–209 | 1, 2, unnumbered | unnumbered_element_heading |
| d3d70fe8f5d65cf19af91bfa8c4ca3f0.xml / a1 |  | 143–170 | 1 | analysis_basis_unresolved, end_boundary_needs_review, source_tag_differs_from_pertimbangan_hukum, intro_list_and_discussion_counts_differ, repeated_analysis_signature_needs_review |
| d3d70fe8f5d65cf19af91bfa8c4ca3f0.xml / a2 | ?: 303 ayat 1 ke 2 | 171–188 | 1, 2 | analysis_statute_unresolved, source_tag_differs_from_pertimbangan_hukum |
| d3d70fe8f5d65cf19af91bfa8c4ca3f0.xml / a3 |  | 344–372 | 1 | analysis_basis_unresolved, end_boundary_needs_review, source_tag_differs_from_pertimbangan_hukum, repeated_analysis_signature_needs_review |
| d3d70fe8f5d65cf19af91bfa8c4ca3f0.xml / a4 | ?: 303 ayat 1 ke 2 | 373–394 | 1, 2 | analysis_statute_unresolved, source_tag_differs_from_pertimbangan_hukum |
| 30f277f0a630905bb4fb1a4a3bc6d965.xml / a1 | UU 35/2009: 114 ayat 1 | 112–151 | 1, 2, 3, 4 | none detected |
| 87b9de3cf5476cd739b21232d8e5b873.xml / a1 | UU 35/2009: 127 ayat 1 huruf a | 119–135 | 1, 2 | none detected |
| d1fb113ef7ec98042a175c0fe70c9f0d.xml / a1 | UU 35/2009: 114 ayat 1 | 138–163 | 1, 2 | judicial_cue_from_adjacent_context, source_tag_differs_from_pertimbangan_hukum |

## Inspect the element boundaries

### PN Bondowoso 170/Pid.B/2012

Source: `5fd19e7a0dfbf20538dd6e1bf96c06f3.xml`. Status: `indexed`.

- `a1_e1`: lines 210:0–213:223; unsur 1 barang siapa
- `a1_e2`: lines 214:0–222:88; unsur 2 mengambil barang sesuatu
- `a1_e3`: lines 223:0–243:151; unsur 3 yang seluruhnya atau sebagian kepunyaan orang lain

### PN Wonosari 1/Pid.B/2017

Source: `73cfb187fc23d3634b5ada048c158b8d.xml`. Status: `indexed`.

- `a1_e1`: lines 213:0–215:525; ad 1 unsur barang siapa
- `a1_e2`: lines 216:0–220:340; ad 2 unsur mengambil sesuatu barang
- `a1_e3`: lines 221:0–223:354; ad 3 seluruhnya atau sebagian milik orang lain
- `a1_e4`: lines 224:0–226:373; ad 4 dengan maksud untuk dimiliki secara melawan hukum

### PN Sukoharjo 156/Pid.B/2016

Source: `04bda7971ce08c612dcc9c3cf943b95a.xml`. Status: `indexed`.

- `a1_e1`: lines 119:0–122:57; ad 1 unsur barang siapa
- `a1_e2`: lines 123:0–126:125; ad 2 mengambil sesuatu barang
- `a1_e3`: lines 127:0–129:199; ad 3 yang seluruhnya atau sebagian kepunyaan orang lain
- `a1_e4`: lines 130:0–135:149; ad 4 dengan maksud untuk dimiliki secara melawan hukum

### PN Bale Bandung 891/Pid.B/2017

Source: `0111e5a2c35be09fbd7c7896bbd6e884.xml`. Status: `indexed`.

- `a1_e1`: lines 110:93–113:63; ad 1 unsur barang siapa
- `a1_e2`: lines 113:64–115:63; ad 2 unsur mengambil barang sesuatu yang seluruhnya atau sebagian kepunyaan orang lain
- `a1_e3`: lines 115:64–116:722; ad 3 unsur dengan maksud untuk dimiliki secara melawan hukum

### PN Sidoarjo 13/Pid.S/2017

Source: `23eb5fc696ed9513ae6aa8ee13dde789.xml`. Status: `indexed`.

- `a1_e1`: lines 235:0–237:394; ad 1 unsur barang siapa
- `a1_e2`: lines 238:0–241:163; ad 2 unsur mengambil barang sesuatu yang seluruhnya atau sebagian kepunyaan orang lain dengan maksud untuk dimiliki secara melawan hukum

### PN Pekalongan 267/Pid.B/2018

Source: `00433101e978e7a6c991782933051ac5.xml`. Status: `indexed`.

- `a1_e1`: lines 218:0–221:556; ad 1 unsur barang siapa
- `a1_e2`: lines 222:0–236:95; ad 2 unsur mengambil barang sesuatu
- `a1_e3`: lines 237:0–240:96; ad 3 unsur yang sebagian atau seluruhnya milik orang lain
- `a1_e4`: lines 241:0–245:97; ad 4 unsur dengan maksud untuk dimiliki secara melawan hukum
- `a1_e5`: lines 246:0–260:96; ad 5 unsur yang didahului disertai atau diikuti dengan kekerasan atau ancaman kekerasan terhadap orang dengan maksud untuk mempersiapkan atau mempermudah atau dalam hal tertangkap tangan untuk memungkinkan melarikan diri sendiri atau peserta lainnya atau untuk tetap menguasai barang yang dicuri itu tetap ada ditangan
- `a1_e6`: lines 261:0–268:96; ad 6 unsur jika perbuatan dilakukan oleh dua orang atau lebih dengan bersekutu

### PN Blora 4/Pid.Sus/2015

Source: `0009b7fa2e45129b1755ddbdf35c7eec.xml`. Status: `indexed`.

- `a1_e1`: lines 300:93–302:413; ad 1 unsur barangsiapa
- `a1_e2`: lines 303:0–331:402; ad 2 unsur dengan sengaja dan tanpa hak menggunakan merek yang sama pada keseluruhannya dengan merek terdaftar milik pihak lain untuk barang dan atau jasa sejenis yang diproduksi dan atau diperdagangkan
- `a2_e1`: lines 335:93–336:266; ad 1 unsur barangsiapa
  Flags: possible_reuse_of_earlier_reasoning.
- `a2_e2`: lines 336:267–375:594; ad 2 unsur dengan sengaja dan tanpa hak menggunakan merek yang sama pada pokoknya dengan merek terdaftar milik pihak lain untuk barang dan atau jasa sejenis yang diproduksi dan atau diperdagangkan

### Bale Bandung joint-citation example

Source: `0013e8cdeaab97f04b4601d46a008546.xml`. Status: `indexed`.

- `a1_e1`: lines 339:0–342:762; a d 1 barang siapa
- `a1_e2`: lines 342:763–343:2096; a d 2 unsur membuat surat palsu atau memalsukan surat yang dapat menerbitkan sesuatu hak sesuatu perikatan atau yang dapat menghapuskan utang atau yang dapat menjadi bukti tentang sesuatu hal
- `a1_e3`: lines 343:2097–344:987; a d 3 unsur dengan maksud akan menggunakan atau menyuruh orang lain menggunakan surat itu seolah olah surat itu asli dan tidak dipalsukan
- `a1_e4`: lines 344:988–345:546; a d 4 unsur penggunaan surat palsu tersebut dapat menimbulkan suatu kerugian
- `a1_e5`: lines 346:0–348:580; ad 5 unsur penyertaan

### 8e7268b438eb580855a0fdcb51e33c5a.xml

Source: `8e7268b438eb580855a0fdcb51e33c5a.xml`. Status: `indexed`.

- `a1_e1`: lines 118:0–123:131; tentang unsur setiap orang
  Flags: unnumbered_element_heading.
- `a1_e2`: lines 124:0–135:348; tentang unsur dengan sengaja memproduksi atau mengedarkan sediaan farmasi dan atau alat kesehatan yang tidak memenuhi standar dan atau persyaratan keamanan khasiat atau kemanfaatan dan mutu sebagaimana dimaksud dalam pasal 98 ayat 2 dan ayat 3
  Flags: unnumbered_element_heading.

### a30e74956143a4b4f5484edc223763e1.xml

Source: `a30e74956143a4b4f5484edc223763e1.xml`. Status: `indexed`.

- `a1_e1`: lines 243:0–246:110; ad 1 unsur setiap orang
- `a1_e2`: lines 247:0–259:126; ad 2 unsur tanpa hak atau melawan hukum
- `a1_e3`: lines 259:127–293:261; ad 3 unsur menawarkan untuk dijual menjual membeli menerima menjadi perantara dalam jual beli menukar atau menyerahkan narkotika golongan i bukan tanaman yang beratnya melebihi 5 lima gram
- `a1_e4`: lines 294:0–297:112; ad 4 unsur dengan sengaja
- `a1_e5`: lines 298:0–322:312; ad 5 unsur memproduksi atau mengedarkan sediaan farmasi dan atau alat kesehatan yang tidak memenuhi standar dan atau persyaratan keamanan khasiat atau kemanfaatan dan mutu sebagaimana dimaksud dalam pasal 98 ayat 2 dan ayat 3

### d05fc73a63fd6287cd56f693d9dbf875.xml

Source: `d05fc73a63fd6287cd56f693d9dbf875.xml`. Status: `indexed`.

- `a1_e1`: lines 100:0–103:293; ad 1 unsur barang siapa
- `a1_e2`: lines 104:0–110:117; ad 2 unsur mengambil barang sesuatu
- `a1_e3`: lines 111:0–116:117; ad 3 unsur yang seluruhnya atau sebagian adalah kepunyaan orang lain
- `a1_e4`: lines 117:0–123:133; ad 4 unsur dengan maksud untuk dimiliki secara melawan hukum
- `a1_e5`: lines 124:0–129:117; ad 5 unsur yang didahului disertai atau diikuti dengan kekerasan atau ancaman kekerasan terhadap orang
- `a1_e6`: lines 130:0–136:121; ad 6 unsur dengan maksud untuk mempersiapkan atau mempermudah pencurian atau dalam hal tertangkap tangan untuk memungkinkan melarikan diri sendiri atau peserta lainnya atau untuk tetap menguasai barang yang dicuri

### 90d8bae309428ea5448b2129f4fb7963.xml

Source: `90d8bae309428ea5448b2129f4fb7963.xml`. Status: `indexed`.

- `a1_e1`: lines 129:93–132:94; ad 1 barangsiapa
- `a1_e2`: lines 133:0–138:96; ad 2 mengambil barang yang seluruhnya atau sebagian milik orang lain
- `a1_e3`: lines 138:97–141:97; ad 3 dengan maksud memiliki barang itu dengan melawan hukum
- `a1_e4`: lines 141:98–145:431; ad 4 untuk dapat masuk ke tempat kejahatan atau untuk dapat mengambil barang yang akan dicuri dengan jalan membongkar memecah atau memanjat atau memakai anak kunci palsu perintah palsu atau pakaian pakaian palsu

### 3983178d5e7b11c9b60acfec7e59046d.xml

Source: `3983178d5e7b11c9b60acfec7e59046d.xml`. Status: `indexed`.

- `a1_e1`: lines 133:0–137:60; ad 1 barang siapa
- `a1_e2`: lines 137:61–144:110; ad 2 mengambil sesuatu barang
- `a1_e3`: lines 145:0–146:587; ad 3 sebagian atau seluruhnya kepunyaan orang lain
- `a1_e4`: lines 147:0–164:163; ad 4 dengan maksud untuk dimiliki dengan secara melawan hukum hak

### 9a0bbb0c1a958904c3e4643ffa054863.xml

Source: `9a0bbb0c1a958904c3e4643ffa054863.xml`. Status: `indexed`.

- `a1_e1`: lines 96:0–100:71; menimbang bahwa dibuktikan unsur ke 1
- `a1_e2`: lines 101:0–106:71; menimbang bahwa dibuktikan unsur ke 2
- `a1_e3`: lines 107:0–111:71; menimbang bahwa dibuktikan unsur ke 3
- `a1_e4`: lines 112:0–115:71; menimbang bahwa dibuktikan unsur ke 4
- `a1_e5`: lines 116:0–120:71; menimbang bahwa dibuktikan unsur ke 5

### 49363cdbfac6c2ae265c235ff302413f.xml

Source: `49363cdbfac6c2ae265c235ff302413f.xml`. Status: `indexed`.

- `a1_e1`: lines 96:0–98:106; ad 1 unsur barang siapa
- `a1_e2`: lines 99:0–104:97; ad 2 unsur mengambil suatu barang sesuatu seluruhnya atau sebagian kepunyaan orang lain dengan maksud untuk dimiliki secara melawan hukum
- `a1_e3`: lines 105:0–107:108; ad 3 unsur yang untuk masuk ke tempat melakukan kejahatan atau untuk sampai pada barang yang diambilnya dilakukan dengan merusak memotong atau memanjat atau dengan memakai anak kunci palsu perintah palsu atau pakaian jabatan palsu

### 5a332a7c9451f24925b70b87b3af6537.xml

Source: `5a332a7c9451f24925b70b87b3af6537.xml`. Status: `indexed`.

- `a1_e1`: lines 274:0–279:94; ad 1 unsur barangsiapa
- `a1_e2`: lines 280:0–284:117; ad 2 unsur dengan sengaja
- `a1_e3`: lines 285:0–291:636; ad 3 unsur memiliki dengan melawan hak
- `a1_e4`: lines 292:0–293:968; ad 4 unsur barang tersebut seluruhnya atau sebagian milik orang lain
- `a1_e5`: lines 294:0–296:1295; ad 5 unsur barang tersebut ada pada dirinya bukan karena kejahatan
- `a1_e6`: lines 297:0–300:835; ad 6 unsur orang yang memegang barang itu berhubungan dengan pekerjaan atau jabatan atau karena ia mendapat upah uang

### 83cb28c53c44da2324bb18f86211be69.xml

Source: `83cb28c53c44da2324bb18f86211be69.xml`. Status: `indexed`.

- `a1_e1`: lines 192:0–194:818; ad 1 unsur barang siapa
- `a1_e2`: lines 195:0–202:171; ad 2 unsur melakukan penganiayan berat yang dilakukan dengan rencana lebih dahulu
- `a1_e3`: lines 203:0–207:306; ad unsur dilakukan dalam perbuatan penyertaan
  Flags: unnumbered_element_heading.

### d3d70fe8f5d65cf19af91bfa8c4ca3f0.xml

Source: `d3d70fe8f5d65cf19af91bfa8c4ca3f0.xml`. Status: `indexed`.

- `a1_e1`: lines 147:0–170:223; unsur 1 barang siapa
- `a2_e1`: lines 173:91–177:127; unsur 1 barang siapa
- `a2_e2`: lines 177:128–187:108; unsur 2 dengan tidak berhak sengaja mengadakan atau memberi kesempatan untuk main judi kepada umum atau sengaja turut campur dalam perusahaan untuk itu biarpun ada atau tidak ada perjanjiannya atau caranya apa jugapun untuk memakai kesempatan itu
  Flags: possible_reuse_of_earlier_reasoning.
- `a3_e1`: lines 348:0–372:223; unsur 1 barang siapa
- `a4_e1`: lines 377:0–381:127; unsur 1 barang siapa
- `a4_e2`: lines 382:0–393:154; unsur 2 dengan tidak berhak sengaja mengadakan atau memberi kesempatan untuk main judi kepada umum atau sengaja turut campur dalam perusahaan untuk itu biarpun ada atau tidak ada perjanjiannya atau caranya apa jugapun untuk memakai kesempatan itu
  Flags: possible_reuse_of_earlier_reasoning.

### 30f277f0a630905bb4fb1a4a3bc6d965.xml

Source: `30f277f0a630905bb4fb1a4a3bc6d965.xml`. Status: `indexed`.

- `a1_e1`: lines 117:0–119:322; ad i barang siapa
- `a1_e2`: lines 120:0–136:110; ad 2 tanpa hak dan melawan hukum
- `a1_e3`: lines 137:0–143:106; ad 3 menawarkan untuk dijual menjual membeli menerima menjadi perantara dalam jual beli menukar atau menyerahkan
- `a1_e4`: lines 144:0–150:203; ad 4 narkotika golongan i bentuk tanaman

### 87b9de3cf5476cd739b21232d8e5b873.xml

Source: `87b9de3cf5476cd739b21232d8e5b873.xml`. Status: `indexed`.

- `a1_e1`: lines 121:56–124:136; ad 1 unsur setiap orang
- `a1_e2`: lines 124:137–134:176; ad 2 unsur penyalah guna narkotika golongan 1 untuk diri sendiri

### d1fb113ef7ec98042a175c0fe70c9f0d.xml

Source: `d1fb113ef7ec98042a175c0fe70c9f0d.xml`. Status: `indexed`.

- `a1_e1`: lines 140:0–149:262; unsur ke 1 tanpa hak atau melawan hukum
- `a1_e2`: lines 150:0–162:72; unsur ke 2 memiliki menyimpan menguasai membeli atau menyediakan narkotika golongan i dalam bentuk bukan tanaman

### cff233d6b1031bbd6423346b13a4f7fe.xml

Source: `cff233d6b1031bbd6423346b13a4f7fe.xml`. Status: `indexed`.



## Candidate details

These are rule-generated candidates, not reviewed labels or a benchmark. All candidates still need semantic and boundary review. Source-coordinate checks only establish traceability.

| Case | Candidate legal basis | Source lines | Element numbers | Flags |
| --- | --- | --- | --- | --- |
| 17eb424fdc5c36bec78c7a1b799c733e.xml / a1 | UU 23/2002: 81 ayat 2 | 75–87 | 1, 2 | source_tag_differs_from_pertimbangan_hukum, repeated_analysis_signature_needs_review |
| 17eb424fdc5c36bec78c7a1b799c733e.xml / a2 | UU 23/2002: 81 ayat 2 | 160–172 | 1, 2 | source_tag_differs_from_pertimbangan_hukum, repeated_analysis_signature_needs_review |
| 49257b69ed627e3525479a56574362b5.xml / a1 | KUHP: 363 ayat 1 ke 4 dan ke 5 | 120–186 | 1, 2, 3, 4, 5, 6 | basis_from_preceding_charge_context, source_tag_differs_from_pertimbangan_hukum |
| 245e651bb49aa242a6090f044fc1899d.xml / a1 | KUHP: 362 | 95–137 | 1, 2, 3 | judicial_cue_from_adjacent_context, source_tag_differs_from_pertimbangan_hukum |
| 6e1d67481b6d0ab7350c2363334915cd.xml / a1 | UU 35/2009: 127 ayat 1 a | 196–212 | 1, 2 | end_boundary_needs_review |
| 455968f0f75465bed43e5280eb9403bd.xml / a1 | KUHP: 363 ayat 1 ke 4 | 116–130 | 1, 2 | source_tag_differs_from_pertimbangan_hukum, intro_list_and_discussion_counts_differ |
| 216330ca962355aec4d198c65a75131b.xml / a1 | KUHP: 365 ayat 2 ke dan ke 2 | 158–203 | 1, 2, 2 | article_qualifiers_need_review, end_boundary_needs_review, nonconsecutive_element_numbers |

## Inspect the element boundaries

### 17eb424fdc5c36bec78c7a1b799c733e.xml

Source: `17eb424fdc5c36bec78c7a1b799c733e.xml`. Status: `indexed`.

- `a1_e1`: lines 77:0–79:200; ad 1 unsur barang siapa
- `a1_e2`: lines 80:0–86:149; ad 2 unsur dengan sengaja melakukan tipu muslihat serang kain kebohongan atau membujuk anak untuk melakukan persetubuhan dengannya atau dengan orang lain
- `a2_e1`: lines 163:0–165:213; ad 1 unsur barang siapa
- `a2_e2`: lines 166:0–171:157; ad 2 unsur dengan sengaja melakukan tipu muslihat serang kain kebohongan atau membujuk anak untuk melakukan persetubuhan dengannya atau dengan orang lain

### 49257b69ed627e3525479a56574362b5.xml

Source: `49257b69ed627e3525479a56574362b5.xml`. Status: `indexed`.

- `a1_e1`: lines 127:0–131:689; ad 1 unsur setiap orang
- `a1_e2`: lines 132:0–144:180; ad 2 unsur mengambil barang sesuatu
- `a1_e3`: lines 145:0–149:216; ad 3 unsur yang seluruhnya atau sebagian kepunyaan orang lain
- `a1_e4`: lines 150:0–162:218; ad 4 unsur dengan maksud untuk dimiliki secara melawan hukum
- `a1_e5`: lines 163:0–172:286; ad 5 unsur yang dilakukan oleh dua orang atau lebih dengan bersekutu
- `a1_e6`: lines 173:0–184:368; ad 6 unsur untuk masuk ke tempat melakukan kejahatan atau untuk sampai pada barang yang diambilnya dilakukan dengan merusak memotong atau memanjat atau dengan memakai anak kunci palsu perintah palsu atau pakaian jabatan palsu

### 245e651bb49aa242a6090f044fc1899d.xml

Source: `245e651bb49aa242a6090f044fc1899d.xml`. Status: `indexed`.

- `a1_e1`: lines 100:0–115:110; ad 1 mengambil sesuatu barang
- `a1_e2`: lines 116:0–122:110; ad 2 yang seluruhnya atau sebagian termasuk kepunyaan orang lain
- `a1_e3`: lines 123:0–136:53; ad 3 dengan maksud akan memiliki barang itu dengan melawan hukum

### 6e1d67481b6d0ab7350c2363334915cd.xml

Source: `6e1d67481b6d0ab7350c2363334915cd.xml`. Status: `indexed`.

- `a1_e1`: lines 199:0–201:64; ad 1 unsur penyalah guna
- `a1_e2`: lines 202:0–212:521; ad 2 unsur menyalah gunakan narkotika golongan i bagi diri sendiri

### 455968f0f75465bed43e5280eb9403bd.xml

Source: `455968f0f75465bed43e5280eb9403bd.xml`. Status: `indexed`.

- `a1_e1`: lines 119:51–122:327; ad

1 unsur barangsiapa
- `a1_e2`: lines 122:328–129:638; ad

2 unsur m engambil barang sesuatu seluruhnya atau sebagian kepunyaan orang lain dengan maksud untuk dimiliki secara melawan hukum

### 216330ca962355aec4d198c65a75131b.xml

Source: `216330ca962355aec4d198c65a75131b.xml`. Status: `indexed`.

- `a1_e1`: lines 161:58–163:478; ad 1 unsur barang siapa
- `a1_e2`: lines 163:479–181:65; ad 2 unsur mengambil suatu barang yang sebagian atau seluruhnya kepunyaan orang lain dengan maksud akan dimiliki secara melawan hukum yang didahului disertai atau diikuti dengan kekerasan atau ancaman kekerasan terhadap orang dengan maksud akan menyiapkan atau memudahkan pencurian itu atau jika tertangkap tangan supaya ada kesempatan bagi dirinya sendiri atau bagi kawannya yang turut melakukan kejahatan itu akan melarikan diri atau supaya barang yang dicuri itu tetap ada ditangannya
- `a1_e3`: lines 182:0–203:555; ad 2 unsur yang dilakukan oleh dua orang atau lebih dengan bersekutu

### 9f812b49afcc364e0ddc2bd5d79e0434.xml

Source: `9f812b49afcc364e0ddc2bd5d79e0434.xml`. Status: `indexed`.


