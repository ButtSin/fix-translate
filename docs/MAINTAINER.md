# Обслуживание и публикация пакета

Здесь собраны технические детали сборки, публикации и бинарного патча.
Пользовательская установка и работа переводчика описаны в
[README.md](../README.md).

## Подготовка к прямым командам

Пакет не содержит файлов игры.

- `tools\validate_ru.py` файлы игры не нужны.
- `tools\install_ru.py` сам берёт файлы из переданного каталога игры;
  копировать их в пакет не нужно.
- Для прямого запуска `tools\repack_ru.py` и `tools\patch_exe_ru.py` нужны
  оригинальные `resources\packed\afterbirthp.a` и `isaac-ng.exe`: скопируйте
  `afterbirthp.a` из `resources\packed` в корень пакета, а `isaac-ng.exe` —
  рядом с ним, либо передайте полные пути аргументами.

Требуется Python 3.10+. Порядок установки описан в README: Python Install
Manager, затем `py install 3.13`. Внешние Python-пакеты не используются.

Во всех командах ниже `<путь-к-игре>` — это папка установки игры, в которой
лежат `isaac-ng.exe` и `resources\packed\afterbirthp.a`.

Все CLI-команды ниже выполняются из корня пакета — папки, где лежат
`README.md` и папка `tools`. Поэтому путь к скриптам начинается с `tools\`.
Если терминал открыт уже внутри `tools`, префикс `tools\` нужно убрать.

## CLI для локальной проверки перевода

Для обычной установки и отката пользователь может дважды щёлкнуть
`tools\install.bat` или `tools\restore.bat`. Ниже — те же действия из
командной строки.

Переводчику рекомендуется меню `tools\translator.bat`. Те же действия из
командной строки:

```bat
py tools\validate_ru.py
py tools\install_ru.py apply --dev "<путь-к-игре>"
py tools\install_ru.py restore "<путь-к-игре>"
```

`--dev` пропускает **только** сравнение итогового SHA-256 архива с
`EXPECTED_OUTPUT`. Проверка исходных файлов игры, внутренних контрольных
сумм, exe-патча, резервных копий и отката остаётся включённой. Перед
следующим `--dev` или обычным `apply` сначала выполните `restore`.

## Извлечение английского оригинала

Английские ресурсы игры не хранятся в репозитории. Для сверки перевода нужен
**оригинальный** `afterbirthp.a` с SHA-256
`28a3c1638f90a9902d374be01bd2acbdbb39e4e5655ee83f859d38ad831c8e79`:

```bat
py tools\extract_source.py backups\afterbirthp.a.original original-sources
```

Если игра ещё не патчилась, укажите путь к её архиву. Скрипт проверит SHA-256
и создаст:

```text
original-sources\info_display.original.xml
original-sources\stringtable_pc.original.sta
original-sources\items.original.xml
original-sources\stringtable.original.sta
```

Уже пропатченный архив скрипт отклоняет. Каталог `original-sources` не
следует коммитить: он содержит ресурсы игры.

Низкоуровневая альтернатива через встроенный архиватор распаковывает весь
архив:

```bat
py tools\archive.py extract backups\afterbirthp.a.original out
```

Оригинальная запись 8908 окажется в
`out\_unnamed\4993d72f-a8b1ef6e.bin`. Этот вариант не проверяет SHA-256
архива, поэтому при ошибке можно случайно извлечь уже русскую запись.

## Текущие параметры записей

`afterbirthp.a`, запись `8908`:

```text
resources/info_display.xml
hashA = 0x4993d72f
hashB = 0xa8b1ef6e
original: decoded size = 352213, checksum = 0x5d5d06ee
Russian:  decoded size = 531286, checksum = 0xeb4fda67
```

`afterbirthp.a`, запись `10349`:

```text
resources/stringtable_pc.sta
hashA = 0xdae04616
hashB = 0x14284c8d
original: decoded size = 7545,   checksum = 0x8db0f1e3
Russian:  decoded size = 7643,   checksum = 0x97f64dc5
```

После изменения переводов эти размеры и контрольные суммы нужно обновить.

## Сборка релиза без установки

Проверить исходники и манифест:

```bat
py tools\validate_ru.py
py tools\update_manifest.py --check
```

Собрать строго проверенные релизные файлы:

```bat
py tools\repack_ru.py afterbirthp.a afterbirthp.ru.a
py tools\patch_exe_ru.py isaac-ng.exe isaac-ng.ru.exe
```

Ожидаемые SHA-256 текущего релиза:

```text
afterbirthp.ru.a
f14497ff20e4df9b3ece05ad5eba1d995af01478292432f9164c92e7d1a68d49

isaac-ng.ru.exe
6a910320a43763b2a1f9033a0125b89788c52b7effbe25492abfa28990573f39
```

## Локальная сборка после правок

После изменения перевода итоговый SHA-256 архива изменится. Для тестовой
сборки без установки в игру используйте:

```bat
py tools\repack_ru.py afterbirthp.a afterbirthp.test.a --allow-unpinned
```

Флаг отключает только сравнение итогового архива с `EXPECTED_OUTPUT`.
Проверка исходного `afterbirthp.a`, замена двух записей и внутренние
контрольные суммы продолжают проверяться. Скрипт печатает фактический
SHA-256 тестового архива.

## Что обновить перед публикацией

После успешной проверки в игре:

1. Замените `EXPECTED_OUTPUT` в `tools/repack_ru.py` на фактический SHA-256
   нового архива.
2. Обновите в разделах «Текущие параметры записей» и «Сборка релиза без
   установки» этого документа `decoded size`, `checksum` и ожидаемый SHA-256
   `afterbirthp.ru.a`. Значения печатает `py tools\validate_ru.py`.
3. Если менялся патч `isaac-ng.exe`, обновите данные из следующего раздела.
4. Пересчитайте манифест:

   ```bat
   py tools\update_manifest.py
   ```

## Если игра обновилась

Старые `EXPECTED_SOURCE`, `EXPECTED_OUTPUT`, `EXE_ORIGINAL`, `EXE_PATCHED`
и байтовые смещения патча относятся только к поддерживаемому билду.

1. Закройте игру и в Steam выполните «Проверить целостность файлов игры».
   Не восстанавливайте `backups` от предыдущего билда.
2. Зафиксируйте новую версию игры и новые SHA-256 оригинальных
   `afterbirthp.a` и `isaac-ng.exe`. Обновите `EXPECTED_SOURCE` в
   `tools/repack_ru.py` и поле `target` в `manifest.json` (или
   `DEFAULT_TARGET` в `tools/update_manifest.py`).
3. Извлеките новые оригинальные ресурсы через `tools/extract_source.py` и
   сверьте ключи записей. Если ключи изменились, обновите `KEYS` в
   `tools/repack_ru.py` и `OUTPUTS` в `tools/extract_source.py`.
4. Актуализируйте переводы и справочник `translation/items-id-name.md`, если
   изменился состав объектов. Запустите `tools/validate_ru.py`.
5. Соберите тестовый архив через `repack_ru.py --allow-unpinned`, проверьте
   в игре и закрепите новый `EXPECTED_OUTPUT` и размеры/контрольные суммы в
   этом документе.
6. Проверьте новый `isaac-ng.exe`: старые смещения и байты нельзя переносить
   вслепую. Обновите `edits`, `originalSha256` и `patchedSha256` в
   `patches/isaac-ng.ru.patch.json`; обновите `EXE_ORIGINAL` и `EXE_PATCHED`
   в `tools/install_ru.py`; при необходимости обновите ожидаемые адреса и
   длины подписей в `tools/validate_ru.py`. Если машинный код изменился,
   может потребоваться новая реверс-инженерная адаптация патча.
7. Перед установкой новой версии пакета удалите или переименуйте старую
   папку `backups`: установщик сверяет её с новыми SHA-256 оригиналов.
8. Обновите версию в README, выполните `py tools\update_manifest.py` и
   полный цикл проверок ниже.

## Патч `isaac-ng.exe`

Файл `patches/isaac-ng.ru.patch.json` содержит:

- `originalSha256` — хеш поддерживаемого оригинального `isaac-ng.exe`;
- `patchedSha256` — ожидаемый хеш после применения правок;
- `edits` — пары `[offset, hex]`, где `offset` — абсолютное смещение в exe,
  а `hex` — новые байты.

Текущее соответствие подписей:

| Стат | English | Подпись в exe |
|---|---|---|
| Speed | Speed | Скорость |
| Tears | Tears | Скорострельность |
| Damage | Damage | Урон |
| Range | Range | Дальность |
| Shot speed | Shot speed | Скорость снаряда |
| Luck | Luck | Удача |

Хеши:

```text
original c8337b957b7805aee1eac0c49cc7a8ea7ba2e195c7f84a0ab41051406df9426a
patched  6a910320a43763b2a1f9033a0125b89788c52b7effbe25492abfa28990573f39
```

В патче 15 неперекрывающихся правок. Четырнадцать изменяют код, переходы и
ссылки; последняя записывает блок строк в свободный участок `.rdata` по
файловому смещению `8511776` (`0x81e120`).

Нельзя просто заменить строку на другую длины: строки находятся по
фиксированным виртуальным адресам и на них ссылаются инструкции exe. При
изменении длины потребуется пересчитать адреса, размеры и переходы, а затем
обновить ожидания в `tools/validate_ru.py`. Текущие адреса подписей:

```text
Speed      -> 0x00c1fb20, длина 17
Tears      -> 0x00c1fb90, длина 33
Damage     -> 0x00c1fb3e, длина 9
Range      -> 0x00c1fb48, длина 19
Shot speed -> 0x00c1fb5c, длина 32
Luck       -> 0x00c1fb7e, длина 11
```

После сборки и проверки нового exe одновременно обновите:

1. `patchedSha256` в `patches/isaac-ng.ru.patch.json`;
2. `EXE_PATCHED` в `tools/install_ru.py`;
3. ожидаемый SHA-256 `isaac-ng.ru.exe` в этом документе;
4. `tools/validate_ru.py`, если менялись адреса, длины или соответствие
   подписей;
5. `manifest.json` командой `py tools\update_manifest.py`.

## Финальная проверка перед публикацией

```bat
py tools\validate_ru.py
py tools\update_manifest.py --check
py tools\repack_ru.py afterbirthp.a afterbirthp.ru.a
py tools\patch_exe_ru.py isaac-ng.exe isaac-ng.ru.exe
```

`update_manifest.py` пересчитывает размеры и SHA-256 файлов пакета, кроме
самого манифеста; `--check` только проверяет его без записи. В релиз не
должны попадать архив или exe, собранные с `--allow-unpinned`.

## Почему обычный мод не работал технически

Repentance+ читает ванильные подробные описания из упакованного
`resources/packed/afterbirthp.a`. Обычный `info_display.xml` в папке мода
применяется только к содержимому модов и не переопределяет ванильные
записи. Аналогично `stringtable_pc.sta` из папки мода не смог заменить
упакованную таблицу.

Поле `checksum` в каталоге `ARCH000` — не CRC, а `mount_checksum`: свёртка
KAGE с инициализацией `0xABABEB98`, вращением и сложением 32-битных слов.
На результат влияют остаточные байты последнего неполного 512-байтного
блока: буфер чанка не обнуляется между чтениями. Поэтому пересборка обычным
архиватором с CRC даёт несовместимый архив.

Для `ARCH000` версии 2 нужны корректные raw-Deflate-блоки, флаг последнего
блока и обновлённые `offset`, `size`, `checksum` и `tableOffset`. Это делает
`tools/archive.py`.

В пакете исправлено три части:

1. `tools/repack_ru.py` заменяет ровно две записи `afterbirthp.a` и
   пересобирает архив версии 2; остальные 10351 запись проходят без
   изменений.
2. `patches/isaac-ng.ru.patch.json` применяет 15 точных байтовых правок к
   поддерживаемому `isaac-ng.exe` и проверяет SHA-256 оригинала и результата.
3. `tools/install_ru.py` проверяет исходные файлы, создаёт резервные копии,
   собирает результат на стороне пользователя и откатывает замену при ошибке.

## Состав пакета

```text
README.md                             инструкция для пользователя и переводчика
docs/MAINTAINER.md                    этот документ
translation/info_display.ru.xml       русские описания
translation/stringtable_pc.ru.sta     русская строка выхода
translation/items-id-name.md          справочник ID -> тип -> названия
patches/isaac-ng.ru.patch.json        компактный бинарный патч exe
tools/archive.py                      ARCH000 reader/repacker
tools/repack_ru.py                    перепаковка двух записей
tools/patch_exe_ru.py                  применение патча exe
tools/install_ru.py                   установка, --dev-тест и откат
tools/install.bat                     установка двойным кликом
tools/restore.bat                     откат двойным кликом
tools/validate_ru.py                  проверка переводов, справочника и патча
tools/update_manifest.py              обновление manifest.json
tools/extract_source.py               извлечение оригинальных ресурсов
tools/translator.bat                  меню переводчика для Windows
tools/translator_gui.ps1              логика меню переводчика
licenses/LICENSE                      лицензия archive.py (GPL-3.0)
manifest.json                         SHA-256 файлов пакета
```

## Источники и ограничения

- `tools/archive.py` взят из открытого проекта
  [the-browsing-of-isaac](https://github.com/chiikabu/the-browsing-of-isaac),
  `scripts/recomp/assets/archive.py`; распространяется под GPL-3.0,
  полный текст находится в `licenses/LICENSE`.
- Испанский ES+ использован как эталон формата и источник подхода к
  динамическим характеристикам:
  <https://steamcommunity.com/sharedfiles/filedetails/?id=3851126688>.
- Патч рассчитан на точный SHA-256 `afterbirthp.a` и `isaac-ng.exe`.
  После обновления игры установщик остановится и не станет менять
  незнакомые файлы. Для новой версии потребуется пересобрать записи и
  патч exe.
- Онлайн-режим и достижения с изменёнными файлами игры отдельно не
  проверялись. Для распространения безопаснее применять патч только к
  локальной копии игры и сохранять штатный откат.
