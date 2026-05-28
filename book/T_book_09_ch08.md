## 8. Интерфейс с системой UNIX (троичная эмуляция)

В этой главе рассматривается низкоуровневый интерфейс с операционной системой, работающей в режиме троичной эмуляции. Функции этой главы обеспечивают прямой доступ к системным вызовам.

### 8.1. Дескрипторы файлов

Дескриптор файла — это целое число типа `tint`, идентифицирующее открытый файл в операционной системе. Стандартные дескрипторы:

- `0t` — стандартный ввод (stdin)
- `1t` — стандартный вывод (stdout)
- `2t` — стандартный вывод ошибок (stderr)

### 8.2. Нижний уровень ввода-вывода (read и write)

Системные вызовы `tread` и `twrite` работают с дескрипторами файлов:

```c
tint n = tread(fd, buf, ntraits);
tint m = twrite(fd, buf, ntraits);
```

- `fd` — дескриптор файла.
- `buf` — указатель на буфер (тип `void *`).
- `ntraits` — количество трайтов для чтения/записи.
- Возвращают количество прочитанных/записанных трайтов или `-1t` при ошибке.

Пример — копирование с использованием низкоуровневого ввода-вывода:

```c
#include <tio.h>

#define BUFSIZE 512t

tint main() {
    tryte buf[BUFSIZE];
    tint n;
    while ((n = tread(0t, buf, BUFSIZE)) > 0t)
        twrite(1t, buf, n);
    return 0t;
}
```

С русскими ключевыми словами:

```c
#включить <tio.h>

#определить РАЗМЕРБУФА 512t

тцел главная() {
    трайт буф[РАЗМЕРБУФА];
    тцел n;
    пока ((n = tread(0t, буф, РАЗМЕРБУФА)) > 0t)
        twrite(1t, буф, n);
    возврат 0t;
}
```

### 8.3. Системные вызовы open, creat, close, unlink

- `tint topen(const tryte *path, tint flags)` — открывает файл. Флаги: `0t` (только чтение), `1t` (только запись), `2t` (чтение и запись).
- `tint tcreat(const tryte *path, tint mode)` — создаёт файл.
- `tint tclose(tint fd)` — закрывает файл.
- `tint tunlink(const tryte *path)` — удаляет файл.

```c
#include <tio.h>

tint main() {
    tint fd = topen("данные.т", 0t);   // открыть на чтение
    if (fd < 0t) {
        print("ошибка открытия\n");
        return 1t;
    }

    tryte buf[100];
    tint n = tread(fd, buf, 100);
    twrite(1t, buf, n);

    tclose(fd);
    return 0t;
}
```

С русскими ключевыми словами:

```c
#включить <tio.h>

тцел главная() {
    тцел fd = topen("данные.т", 0t);
    если (fd < 0t) {
        печать("ошибка открытия\n");
        возврат 1t;
    }

    трайт буф[100];
    тцел n = tread(fd, буф, 100);
    twrite(1t, буф, n);

    tclose(fd);
    возврат 0t;
}
```

### 8.4. Произвольный доступ (tlseek)

`tlseek(fd, offset, whence)` — перемещает позицию в файле. Смещение задаётся в трайтах.

- `whence = 0t` — от начала файла.
- `whence = 1t` — от текущей позиции.
- `whence = 2t` — от конца файла.

```c
tlseek(fd, 0t, 0t);     // переход в начало файла
tlseek(fd, 100t, 1t);   // на 100 трайтов вперёд от текущей позиции
tlseek(fd, 0t, 2t);     // переход в конец файла
```

### 8.5. Пример. Реализация функций tfopen и tgetc

Покажем, как можно реализовать буферизованный ввод-вывод поверх системных вызовов:

```c
#include <tio.h>
#include <tstdlib.h>
#include <tstring.h>

#define BUFSIZE 512t

struct tFILE {
    tint fd;                // дескриптор файла
    tryte buf[BUFSIZE];     // буфер
    tint pos;               // текущая позиция в буфере
    tint end;               // конец данных в буфере
    tint flags;             // флаги: 0 — чтение, 1 — запись
};

tFILE *tfopen(const tryte *path, const tryte *mode) {
    tFILE *fp = (tFILE *) tmalloc(sizeof(tFILE));
    if (fp == 0t)
        return 0t;

    tint flags;
    if (mode[0] == 'r')
        flags = 0t;        // только чтение
    else if (mode[0] == 'w')
        flags = 1t;        // только запись
    else
        flags = 2t;        // чтение и запись

    fp->fd = topen(path, flags);
    if (fp->fd < 0t) {
        tfree(fp);
        return 0t;
    }

    fp->pos = 0t;
    fp->end = 0t;
    fp->flags = 0t;
    return fp;
}

tint tgetc(tFILE *fp) {
    if (fp->pos >= fp->end) {
        // буфер пуст — читаем новую порцию
        fp->end = tread(fp->fd, fp->buf, BUFSIZE);
        if (fp->end <= 0t)
            return 0t;     // конец файла или ошибка
        fp->pos = 0t;
    }
    return fp->buf[fp->pos++];
}

tint tfclose(tFILE *fp) {
    tint result = tclose(fp->fd);
    tfree(fp);
    return result;
}
```

### 8.6. Пример. Печать каталогов

Рекурсивный обход троичной файловой системы:

```c
#include <tio.h>
#include <tstdlib.h>
#include <tstring.h>

struct t_dirent {
    tint inode;
    tryte name[256];
};

tint topendir(const tryte *path);
tint tclosedir(tint fd);
tint treaddir(tint fd, struct t_dirent *entry);

void print_directory(const tryte *path, tint depth) {
    tint fd = topendir(path);
    if (fd < 0t)
        return;

    struct t_dirent entry;
    while (treaddir(fd, &entry) > 0t) {
        // отступ для вложенности
        for (tint i = 0t; i < depth; i = i + 1t)
            print("  ");

        print(entry.name);
        print("\n");

        // если это каталог (inode == 1t), рекурсивно обходим
        if (entry.inode == 1t && entry.name[0] != '.') {
            tryte fullpath[512];
            tstrcpy(fullpath, path);
            tstrcat(fullpath, "/");
            tstrcat(fullpath, entry.name);
            print_directory(fullpath, depth + 1t);
        }
    }
    tclosedir(fd);
}

tint main() {
    print_directory(".", 0t);
    return 0t;
}
```

### 8.7. Пример. Распределитель памяти

Упрощённый менеджер кучи, работающий с трайтами:

```c
#include <tio.h>
#include <tstdlib.h>

#define HEAP_SIZE 4096t
#define ALIGNMENT 1t     // выравнивание в трайтах

static tryte heap[HEAP_SIZE];
static tint heap_free = 0t;   // начало свободной области

typedef struct header {
    tint size;              // размер блока в трайтах
    tint used;              // 0 — свободен, 1 — занят
    struct header *next;    // следующий блок
} Header;

static Header *free_list = 0t;

void *tmalloc(tint n) {
    // выравнивание
    n = (n + ALIGNMENT - 1t) / ALIGNMENT * ALIGNMENT;

    // поиск свободного блока
    Header *prev = 0t;
    Header *curr = free_list;

    while (curr != 0t) {
        if (!curr->used && curr->size >= n) {
            // нашли подходящий блок
            curr->used = 1t;
            return (void *)(curr + 1t);
        }
        prev = curr;
        curr = curr->next;
    }

    // нет подходящего блока — выделяем из кучи
    if (heap_free + n + sizeof(Header) > HEAP_SIZE)
        return 0t;   // не хватает памяти

    Header *new_block = (Header *) &heap[heap_free];
    new_block->size = n;
    new_block->used = 1t;
    new_block->next = 0t;

    if (prev != 0t)
        prev->next = new_block;
    else
        free_list = new_block;

    heap_free = heap_free + n + sizeof(Header);
    return (void *)(new_block + 1t);
}

void tfree(void *ptr) {
    if (ptr == 0t)
        return;

    Header *block = (Header *)ptr - 1t;
    block->used = 0t;

    // слияние соседних свободных блоков
    Header *curr = free_list;
    while (curr != 0t) {
        if (!curr->used && curr->next != 0t && !curr->next->used) {
            curr->size = curr->size + sizeof(Header) + curr->next->size;
            curr->next = curr->next->next;
        } else {
            curr = curr->next;
        }
    }
}
