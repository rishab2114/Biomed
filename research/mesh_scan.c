/* Reads one PubMed XML file on stdin; writes int32 records to stdout: year, n, n MeSH descriptor numbers.
   Used by research/run_frequency_matched_bridge.py. Build: cc -O2 -o mesh_scan mesh_scan.c */
#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(void) {
    size_t cap = 1 << 28, len = 0, got;
    char *buf = malloc(cap + 1);
    if (!buf) return 1;
    while ((got = fread(buf + len, 1, cap - len, stdin)) > 0) {
        len += got;
        if (len == cap) {
            cap *= 2;
            if (!(buf = realloc(buf, cap + 1))) return 1;
        }
    }
    buf[len] = 0;
    int32_t out[4096];
    int32_t n = 0, year = 0;
    long articles = 0;
    for (char *p = buf; (p = strchr(p, '<')); p++) {
        if (!strncmp(p, "<PubmedArticle>", 15)) {
            n = 0;
            year = 0;
        } else if (!strncmp(p, "<PubDate>", 9) && !year) {
            char *end = strstr(p, "</PubDate>");
            for (char *q = p + 9; end && q < end - 3; q++)
                if (isdigit(q[0]) && isdigit(q[1]) && isdigit(q[2]) && isdigit(q[3])) {
                    year = atoi((char[]){q[0], q[1], q[2], q[3], 0});
                    break;
                }
        } else if (!strncmp(p, "<DescriptorName UI=\"D", 21) && n < 4000) {
            out[2 + n++] = atoi(p + 21);
        } else if (!strncmp(p, "</PubmedArticle>", 16)) {
            articles++;
            if (n && year) {
                out[0] = year;
                out[1] = n;
                fwrite(out, sizeof(int32_t), n + 2, stdout);
            }
        }
    }
    fprintf(stderr, "%ld\n", articles);
    return articles == 0;
}
