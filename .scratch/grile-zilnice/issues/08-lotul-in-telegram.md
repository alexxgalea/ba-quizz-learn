# 08: Lotul în Telegram: acceptă / respinge

**What to build:** după poartă, livrarea trimite lotul la server (numărul PR-ului și, pe item, felul, textul pentru Telegram și fișierele lui), iar Alex primește un mesaj pe item, cu tot textul (întrebarea, codul, variantele cu cea corectă marcată, explicația; la rescrieri, explicația veche sub spoiler), cu ✓ / ✗, și la final „Acceptă tot ce a rămas” (spec › Telegram, › GitHub). Un ✗ șterge fișierele itemului de pe ramura PR-ului și întreabă motivul; un răspuns devine motivul și ajunge pe lista „de refăcut”, iar fără răspuns respingerea rămâne fără motiv. Când toți itemii sunt hotărâți, serverul face merge la PR (commit de merge) și spune că lotul se publică în câteva minute; dacă nu a rămas niciun item, închide PR-ul. Eșecurile unei rulări ajung tot pe Telegram, într-un rând. Rularea următoare citește lista „de refăcut” și o golește pentru itemii refăcuți. Un text peste limita unui mesaj se împarte.

**Blocked by:** 06 (livrarea rulată de mână), 07 (comutatorul livrării).

**Status:** ready-for-agent

- [ ] Clientul HTTP al serverului face și GET, PUT și DELETE; tokenul GitHub vine din mediu, cu drept doar pe acest repo.
- [ ] Teste de server cu Telegram și GitHub false: lotul primit trimite un mesaj pe item; ✗ șterge exact fișierele itemului; motivul ajunge pe lista „de refăcut”; ultimul item hotărât face merge; tot respins închide PR-ul; „Acceptă tot ce a rămas” acceptă doar itemii nehotărâți; un mesaj prea lung se împarte; un chat străin nu poate hotărî nimic.
- [ ] Skill-ul livrării trimite lotul și eșecurile la server și citește lista „de refăcut” la pornire.
- [ ] Probă reală: un lot rulat de mână ajunge pe Telegram; Alex respinge un item cu motiv și acceptă restul; PR-ul se îmbină fără itemul respins, iar Pages servește build-ul nou.
