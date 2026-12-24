/* The writer's behaviour: docs/specs/FLED-0001-run-file-format.md § 4.6,
 * INV-15, INV-16, INV-17, INV-19, INV-20, INV-22, INV-28, INV-29 and
 * INV-135.
 * test_compile.sh builds this as C and as C++ and runs it; with a path
 * argument it also writes test_output_conforms' run there, for the
 * analyser's `check`. Exit 0 when every test passes.
 */
/* MSVC warns on fopen (C4996); the test needs it. snprintf, not sprintf:
 * Apple's headers mark sprintf deprecated (FLED-0038). */
#define _CRT_SECURE_NO_WARNINGS
#include <locale.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "../../include/frameledger.h"

#define HEADER                                                                                     \
    "{\"schema\":1,\"run_id\":\"w1\",\"engine\":\"writer-test\",\"tool\":{\"name\":\"test_writer\"," \
    "\"version\":\"1.0\"},\"build_type\":\"release\",\"commit\":\"abc123\",\"dirty\":false,"         \
    "\"device\":\"test\",\"renderer\":\"test\",\"driver\":\"test\",\"api\":\"opengl-4.5\","           \
    "\"resolution\":[1920,1080],\"render_scale\":1.0,\"vsync\":false,\"pipelined\":true,"            \
    "\"display\":\"offscreen\",\"scene\":\"test\",\"inputs\":[],"                                    \
    "\"started_utc\":\"2026-10-26T12:00:00Z\"}"

/* "w1,view:1,0,frame,cpu_span,0,8.000\n": every row the sizing tests write. */
#define ROW_LEN 35

static int failures = 0;

static void expect(int ok, const char *test, const char *what)
{
    if (!ok) {
        printf("FAIL %s: %s\n", test, what);
        failures++;
    }
}

/* The bytes fled_open writes for HEADER and no static line. */
static size_t opening_len(void)
{
    static char buf[4096];
    fled_writer w;
    fled_open(&w, buf, sizeof buf, "w1", HEADER, NULL);
    return w.len;
}

/* A buffer with room for exactly ten ROW_LEN rows: a row is dropped once
   fewer than FLED_ROW_MAX bytes are free, so the eleventh finds one byte
   short. */
static size_t ten_row_cap(void)
{
    return opening_len() + FLED_CLOSE_MAX + FLED_ROW_MAX + 10 * ROW_LEN - 1;
}

/* The last row written, without its newline. */
static const char *last_row(const fled_writer *w, char *line, size_t cap)
{
    const char *bytes;
    size_t n = fled_pending(w, &bytes), start;
    if (n == 0 || n > cap)
        return "";
    start = n - 1;
    while (start > 0 && bytes[start - 1] != '\n')
        start--;
    memcpy(line, bytes + start, n - 1 - start);
    line[n - 1 - start] = '\0';
    return line;
}

/* INV-15: twenty rows into room for ten; the close line still lands and
   counts the ten drops. */
static void test_drops(void)
{
    static char buf[8192];
    fled_writer w;
    const char *bytes;
    size_t cap = ten_row_cap(), n;
    int i, dropped = 0;
    char close[128];
    fled_open(&w, buf, cap, "w1", HEADER, NULL);
    for (i = 0; i < 20; i++)
        if (fled_row(&w, "view:1", 0, "frame", "cpu_span", 0, 8.0) == FLED_DROPPED)
            dropped++;
    expect(dropped == 10, "test_drops", "ten of twenty rows dropped");
    expect(fled_close(&w, 1) == FLED_OK, "test_drops", "close succeeds");
    n = fled_pending(&w, &bytes);
    expect(n <= cap, "test_drops", "the close line fits the buffer");
    snprintf(close, sizeof close, "# frameledger-close {\"rows_dropped\":%d,\"frames\":1}\n", dropped);
    expect(n >= strlen(close) && memcmp(bytes + n - strlen(close), close, strlen(close)) == 0,
           "test_drops", "the close line counts every drop");
}

/* INV-16: a run written under a comma-decimal locale; test_compile.sh
   passes it to `check`. */
static void test_output_conforms(const char *path)
{
    static const char *const locales[] = {"de_DE.UTF-8", "de_DE.utf8", "de_DE", "German_Germany.1252",
                                          "de-DE"};
    static char buf[1 << 16];
    fled_writer w;
    const char *bytes, *locale = NULL;
    size_t i, n;
    long long frame;
    int refused = 0; /* rows fled_row did not take: a refused row leaves a file that still conforms */
    FILE *file;
    for (i = 0; i < sizeof locales / sizeof locales[0] && locale == NULL; i++)
        locale = setlocale(LC_ALL, locales[i]);
    expect(locale != NULL, "test_output_conforms", "a comma-decimal locale is installed");
    expect(locale == NULL || localeconv()->decimal_point[0] == ',', "test_output_conforms",
           "the locale's decimal point is a comma");
    expect(fled_open(&w, buf, sizeof buf, "w1", HEADER, "{\"draws\":\"1200\"}") == FLED_OK,
           "test_output_conforms", "open succeeds");
    for (frame = 0; frame < 5; frame++) {
        const char *segment = frame < 3 ? "view:1" : "spot:e1m1,a"; /* a comma, so quoted */
        refused += fled_row(&w, segment, frame, "frame", "cpu_span", 0, 8.25 + (double)frame / 3) != FLED_OK;
        refused += fled_row(&w, segment, frame, "frame", "gpu_span", 0, 10.5) != FLED_OK;
        if (frame < 4)
            refused += fled_row(&w, segment, frame, "frame", "wall", 0, 16.667) != FLED_OK;
        refused += fled_row(&w, segment, frame, "cpu", "shadows", 0, 1.0625) != FLED_OK;
        refused += fled_row(&w, segment, frame, "gpu", "shadows/tiles", 1, -0.004) != FLED_OK;
        refused += fled_row(&w, segment, frame, "ext.writer-test", "probes", 0, 123456789.123) != FLED_OK;
    }
    refused += fled_row(&w, "spot:e1m1,a", 3, "event", "cut", 0, 1) != FLED_OK;
    expect(refused == 0, "test_output_conforms", "every row is taken");
    expect(fled_close(&w, 5) == FLED_OK, "test_output_conforms", "close succeeds");
    setlocale(LC_ALL, "C");
    if (path == NULL)
        return;
    n = fled_pending(&w, &bytes);
    file = fopen(path, "wb");
    expect(file != NULL && fwrite(bytes, 1, n, file) == n, "test_output_conforms", "the run is written");
    if (file != NULL)
        fclose(file);
}

/* INV-17: a 65-byte name is refused whole, a 64-byte one taken. */
static void test_name_limit(void)
{
    static char buf[4096];
    char name[FLED_NAME_MAX + 2];
    fled_writer w;
    size_t before;
    memset(name, 'a', FLED_NAME_MAX + 1);
    name[FLED_NAME_MAX + 1] = '\0';
    fled_open(&w, buf, sizeof buf, "w1", HEADER, NULL);
    before = w.len;
    expect(fled_row(&w, "", 0, "cpu", name, 0, 1.0) == FLED_BAD_ARG, "test_name_limit",
           "a 65-byte name is refused");
    expect(w.len == before, "test_name_limit", "a refused row writes nothing");
    name[FLED_NAME_MAX] = '\0';
    expect(fled_row(&w, "", 0, "cpu", name, 0, 1.0) == FLED_OK, "test_name_limit",
           "a 64-byte name is taken");
    expect(fled_row(&w, "", 0, "cpu", "a b", 0, 1.0) == FLED_BAD_ARG, "test_name_limit",
           "a space in a name is refused");
}

/* § 4.4: a run_id of 64 bytes, and a category and either half of a
   segment of 32, are taken, one byte more of each is refused, and so is a
   segment with no colon. */
static void test_part_limits(void)
{
    static char buf[4096];
    char part[FLED_PART_MAX + 2], id[FLED_RUN_ID_MAX + 2], text[2 * FLED_PART_MAX + 4];
    fled_writer w;
    memset(id, 'a', FLED_RUN_ID_MAX + 1);
    id[FLED_RUN_ID_MAX + 1] = '\0';
    expect(fled_open(&w, buf, sizeof buf, id, HEADER, NULL) == FLED_BAD_ARG, "test_part_limits",
           "a 65-byte run_id is refused");
    id[FLED_RUN_ID_MAX] = '\0';
    expect(fled_open(&w, buf, sizeof buf, id, HEADER, NULL) == FLED_OK, "test_part_limits",
           "a 64-byte run_id is taken");
    memset(part, 'a', FLED_PART_MAX + 1);
    part[FLED_PART_MAX + 1] = '\0';
    snprintf(text, sizeof text, "%s:a", part);
    expect(fled_row(&w, text, 0, "cpu", "a", 0, 1.0) == FLED_BAD_ARG, "test_part_limits",
           "a 33-byte segment kind is refused");
    snprintf(text, sizeof text, "a:%s", part);
    expect(fled_row(&w, text, 0, "cpu", "a", 0, 1.0) == FLED_BAD_ARG, "test_part_limits",
           "a 33-byte segment id is refused");
    expect(fled_row(&w, "view", 0, "cpu", "a", 0, 1.0) == FLED_BAD_ARG, "test_part_limits",
           "a segment with no colon is refused");
    snprintf(text, sizeof text, "ext.%.*s", FLED_PART_MAX - 3, part);
    expect(fled_row(&w, "", 0, text, "a", 0, 1.0) == FLED_BAD_ARG, "test_part_limits",
           "a 33-byte category is refused");
    part[FLED_PART_MAX] = '\0';
    snprintf(text, sizeof text, "%s:%s", part, part);
    expect(fled_row(&w, text, 0, "cpu", "a", 0, 1.0) == FLED_OK, "test_part_limits",
           "a segment of two 32-byte halves is taken");
    snprintf(text, sizeof text, "ext.%.*s", FLED_PART_MAX - 4, part);
    expect(fled_row(&w, "", 0, text, "a", 0, 1.0) == FLED_OK, "test_part_limits", "a 32-byte category is taken");
}

/* INV-19: ties go away from zero. 0.0625 and -0.0625 are exact in binary,
   so the tie is real. */
static void test_rounding(void)
{
    static char buf[4096];
    char line[512];
    fled_writer w;
    fled_open(&w, buf, sizeof buf, "w1", HEADER, NULL);
    fled_row(&w, "", 0, "cpu", "a", 0, 0.0625);
    expect(strcmp(last_row(&w, line, sizeof line), "w1,,0,cpu,a,0,0.063") == 0, "test_rounding",
           "0.0625 is written 0.063");
    fled_row(&w, "", 0, "cpu", "b", 0, -0.0625);
    expect(strcmp(last_row(&w, line, sizeof line), "w1,,0,cpu,b,0,-0.063") == 0, "test_rounding",
           "-0.0625 is written -0.063");
    fled_row(&w, "", 0, "cpu", "c", 0, -0.0004);
    expect(strcmp(last_row(&w, line, sizeof line), "w1,,0,cpu,c,0,0.000") == 0, "test_rounding",
           "a negative rounding to zero is 0.000");
}

/* INV-20: NaN, infinity and anything rounding to 1e9 or more are refused
   and write nothing. */
static void test_bad_values(void)
{
    static char buf[4096];
    fled_writer w;
    size_t before;
    fled_open(&w, buf, sizeof buf, "w1", HEADER, NULL);
    before = w.len;
    expect(fled_row(&w, "", 0, "cpu", "a", 0, NAN) == FLED_BAD_ARG, "test_bad_values", "NaN");
    expect(fled_row(&w, "", 0, "cpu", "a", 0, INFINITY) == FLED_BAD_ARG, "test_bad_values", "infinity");
    expect(fled_row(&w, "", 0, "cpu", "a", 0, -INFINITY) == FLED_BAD_ARG, "test_bad_values",
           "negative infinity");
    expect(fled_row(&w, "", 0, "cpu", "a", 0, 1e9) == FLED_BAD_ARG, "test_bad_values", "1e9");
    expect(fled_row(&w, "", 0, "cpu", "a", 0, 999999999.9996) == FLED_BAD_ARG, "test_bad_values",
           "a value rounding up to 1e9");
    expect(w.len == before, "test_bad_values", "refused rows write nothing");
    expect(w.dropped == 0, "test_bad_values", "refused rows are not counted as dropped");
    expect(fled_row(&w, "", 0, "cpu", "a", 0, -999999999.999) == FLED_OK, "test_bad_values",
           "the largest value in size is taken");
}

/* INV-22: with the engine consuming after every ten rows, a buffer with
   room for ten takes thirty. */
static void test_consume_reuses(void)
{
    static char buf[8192];
    fled_writer w;
    const char *bytes;
    int i, dropped = 0;
    fled_open(&w, buf, ten_row_cap(), "w1", HEADER, NULL);
    fled_consume(&w, fled_pending(&w, &bytes));
    for (i = 0; i < 30; i++) {
        if (fled_row(&w, "view:1", 0, "frame", "cpu_span", 0, 8.0) == FLED_DROPPED)
            dropped++;
        if (i % 10 == 9) {
            expect(fled_pending(&w, &bytes) == 10 * ROW_LEN, "test_consume_reuses",
                   "ten rows pending before each consume");
            fled_consume(&w, fled_pending(&w, &bytes));
        }
    }
    expect(dropped == 0, "test_consume_reuses", "no row dropped");
}

/* INV-28: a refused fled_open leaves the writer with nothing pending,
   whatever its memory held, so an engine's flush path writes nothing. */
static void test_failed_open(void)
{
    static char small[16];
    fled_writer w;
    const char *bytes = small;
    memset(&w, 0xa5, sizeof w);
    expect(fled_open(&w, small, sizeof small, "w1", HEADER, NULL) == FLED_BAD_ARG, "test_failed_open",
           "a buffer too small is refused");
    expect(fled_pending(&w, &bytes) == 0 && bytes == NULL, "test_failed_open", "nothing is pending");
    fled_consume(&w, 10);
    expect(fled_pending(&w, &bytes) == 0, "test_failed_open", "consume leaves nothing pending");
    expect(fled_row(&w, "", 0, "cpu", "a", 0, 1.0) == FLED_BAD_ARG, "test_failed_open", "rows are refused");
    expect(fled_close(&w, 0) == FLED_BAD_ARG, "test_failed_open", "close is refused");
}

/* INV-29: whatever fled_json_escape returns, fled_open takes, DEL
   included. */
static void test_escape_opens(void)
{
    static char buf[4096];
    char escaped[64], header[96];
    fled_writer w;
    const char *bytes;
    size_t n;
    n = fled_json_escape(escaped, sizeof escaped, "GPU\x7f\x01\n\"name\"\xc2\x85\xc2\xa0 maps\\new");
    expect(n < sizeof escaped && strcmp(escaped, "GPU\\u007f\\u0001\\n\\\"name\\\"\\u0085\xc2\xa0 maps\\\\new") == 0,
           "test_escape_opens", "DEL, control characters and a backslash are escaped, U+0085 too, and U+00A0 is not");
    snprintf(header, sizeof header, "{\"device\":\"%s\"}", escaped);
    expect(fled_open(&w, buf, sizeof buf, "w1", header, NULL) == FLED_OK, "test_escape_opens",
           "an escaped header opens");
    n = fled_pending(&w, &bytes);
    expect(n >= strlen("# frameledger ") + strlen(header)
               && memcmp(bytes + strlen("# frameledger "), header, strlen(header)) == 0,
           "test_escape_opens", "the header is written as given");
}

/* § 4.1: no row may begin with '#', so a run_id beginning with one is
   refused, and the writer is left with nothing pending. */
static void test_hash_run_id(void)
{
    static char buf[4096];
    fled_writer w;
    expect(fled_open(&w, buf, sizeof buf, "#a", HEADER, NULL) == FLED_BAD_ARG, "test_hash_run_id",
           "a run_id beginning with # is refused");
    expect(fled_pending(&w, NULL) == 0, "test_hash_run_id", "nothing is pending");
    expect(fled_open(&w, buf, sizeof buf, "a#", HEADER, NULL) == FLED_OK, "test_hash_run_id",
           "a # later in the run_id is taken");
}

/* Malformed UTF-8 the analyser's strict decoder refuses: a Latin-1 byte, a
   lone continuation byte, overlong forms of two, three and four bytes, a
   surrogate, a code point past U+10FFFF, a sequence cut short by the
   string's end, and one broken by an ASCII byte. */
static const char *const bad_utf8[] = {"\xe9",         "\x80",         "\xc0\xaf",         "\xe0\x80\xaf",
                                       "\xf0\x80\x80\xaf", "\xed\xa0\x80", "\xf4\x90\x80\x80", "\xe2\x82",
                                       "\xe2\x82\x41"};
#define BAD_UTF8_COUNT (sizeof bad_utf8 / sizeof bad_utf8[0])

/* § 4.1: the file is UTF-8 text. fled_open refuses malformed UTF-8 in
   run_id and both JSON texts, fled_row in a segment, and both take
   well-formed text of two, three and four bytes a character. */
static void test_utf8(void)
{
    static char buf[4096];
    char text[64];
    fled_writer w;
    size_t i, before;
    for (i = 0; i < BAD_UTF8_COUNT; i++) {
        snprintf(text, sizeof text, "a%s", bad_utf8[i]);
        expect(fled_open(&w, buf, sizeof buf, text, HEADER, NULL) == FLED_BAD_ARG, "test_utf8",
               "a run_id that is not UTF-8 is refused");
        snprintf(text, sizeof text, "{\"device\":\"%s\"}", bad_utf8[i]);
        expect(fled_open(&w, buf, sizeof buf, "w1", text, NULL) == FLED_BAD_ARG, "test_utf8",
               "a header that is not UTF-8 is refused");
        expect(fled_open(&w, buf, sizeof buf, "w1", HEADER, text) == FLED_BAD_ARG, "test_utf8",
               "a static line that is not UTF-8 is refused");
        fled_open(&w, buf, sizeof buf, "w1", HEADER, NULL);
        before = w.len;
        snprintf(text, sizeof text, "spot:%s", bad_utf8[i]);
        expect(fled_row(&w, text, 0, "cpu", "a", 0, 1.0) == FLED_BAD_ARG && w.len == before, "test_utf8",
               "a segment that is not UTF-8 is refused and writes nothing");
    }
    expect(fled_open(&w, buf, sizeof buf, "caf\xc3\xa9-\xe2\x82\xac-\xf0\x9d\x84\x9e", HEADER,
                     "{\"scene\":\"\xc3\xa9\xe2\x82\xac\xf0\x9d\x84\x9e\"}") == FLED_OK,
           "test_utf8", "well-formed UTF-8 opens");
    expect(fled_row(&w, "spot:\xc3\xa9\xe2\x82\xac\xf0\x9d\x84\x9e", 0, "cpu", "a", 0, 1.0) == FLED_OK, "test_utf8",
           "a well-formed UTF-8 segment is taken");
}

/* INV-29 for text that is not UTF-8: fled_json_escape writes each byte of
   a malformed sequence as the escape \ufffd, so fled_open still takes
   the result, and well-formed characters pass through. */
static void test_escape_mends_utf8(void)
{
    static char buf[4096];
    char escaped[64], header[96];
    fled_writer w;
    size_t i, n;
    for (i = 0; i < BAD_UTF8_COUNT; i++) {
        n = fled_json_escape(escaped, sizeof escaped, bad_utf8[i]);
        snprintf(header, sizeof header, "{\"device\":\"%s\"}", escaped);
        expect(n < sizeof escaped && fled_open(&w, buf, sizeof buf, "w1", header, NULL) == FLED_OK,
               "test_escape_mends_utf8", "an escaped malformed text opens");
    }
    n = fled_json_escape(escaped, sizeof escaped, "Radeon\xe9 \xc3\xa9");
    expect(n == strlen("Radeon\\ufffd \xc3\xa9") && strcmp(escaped, "Radeon\\ufffd \xc3\xa9") == 0,
           "test_escape_mends_utf8", "a Latin-1 byte becomes \\ufffd and UTF-8 passes through");
    n = fled_json_escape(escaped, 8, "Radeon\xe9");
    expect(n == strlen("Radeon\\ufffd") && strcmp(escaped, "Radeon") == 0, "test_escape_mends_utf8",
           "a \\ufffd that does not fit is not cut in half");
}

/* 1 when the writer's last refusal named `parameter`. */
static int refused(const fled_writer *w, const char *parameter)
{
    return w->refused != NULL && strcmp(w->refused, parameter) == 0;
}

/* After FLED_BAD_ARG, w->refused names the parameter refused; a call that
   succeeds leaves it as it was. */
static void test_refused_names_the_parameter(void)
{
    static char buf[4096];
    fled_writer w;
    expect(fled_open(&w, buf, sizeof buf, "#a", HEADER, NULL) == FLED_BAD_ARG && refused(&w, "run_id"),
           "test_refused_names_the_parameter", "run_id");
    expect(fled_open(&w, buf, sizeof buf, "w1", "{\"a\":\"\xe9\"}", NULL) == FLED_BAD_ARG &&
               refused(&w, "header_json"),
           "test_refused_names_the_parameter", "header_json");
    expect(fled_open(&w, buf, sizeof buf, "w1", HEADER, "") == FLED_BAD_ARG && refused(&w, "static_json"),
           "test_refused_names_the_parameter", "static_json");
    expect(fled_open(&w, buf, 16, "w1", HEADER, NULL) == FLED_BAD_ARG && refused(&w, "cap"),
           "test_refused_names_the_parameter", "cap");
    expect(fled_open(&w, buf, sizeof buf, "w1", HEADER, NULL) == FLED_OK && w.refused == NULL,
           "test_refused_names_the_parameter", "an open clears it");
    expect(fled_row(&w, "spot:\xff", 0, "cpu", "a", 0, 1.0) == FLED_BAD_ARG && refused(&w, "segment"),
           "test_refused_names_the_parameter", "segment");
    expect(fled_row(&w, "", -1, "cpu", "a", 0, 1.0) == FLED_BAD_ARG && refused(&w, "frame"),
           "test_refused_names_the_parameter", "frame");
    expect(fled_row(&w, "", 0, "gpus", "a", 0, 1.0) == FLED_BAD_ARG && refused(&w, "category"),
           "test_refused_names_the_parameter", "category");
    expect(fled_row(&w, "", 0, "cpu", "a b", 0, 1.0) == FLED_BAD_ARG && refused(&w, "name"),
           "test_refused_names_the_parameter", "name");
    expect(fled_row(&w, "", 0, "cpu", "a", -1, 1.0) == FLED_BAD_ARG && refused(&w, "depth"),
           "test_refused_names_the_parameter", "depth");
    expect(fled_row(&w, "", 0, "cpu", "a", 0, NAN) == FLED_BAD_ARG && refused(&w, "value"),
           "test_refused_names_the_parameter", "value");
    expect(fled_row(&w, "", 0, "cpu", "a", 0, 1.0) == FLED_OK && refused(&w, "value"),
           "test_refused_names_the_parameter", "a row taken leaves it");
    expect(fled_close(&w, -1) == FLED_BAD_ARG && refused(&w, "frames"), "test_refused_names_the_parameter",
           "frames");
    fled_close(&w, 1);
    expect(fled_row(&w, "", 0, "cpu", "a", 0, 1.0) == FLED_BAD_ARG && refused(&w, "w"),
           "test_refused_names_the_parameter", "a closed writer");
}

/* INV-135: fled_open refuses a control character, U+0000 to U+001F and
   U+007F to U+009F, in run_id and both JSON texts, fled_row in a segment.
   Each past U+007F is two bytes, C2 80 to C2 9F; the bytes 0x80 to 0x9F
   alone continue
   other characters, so a segment holding the euro sign, E2 82 AC, is
   taken, as are U+00A0 just past the range, U+00C0 (C3 80) and U+1F3AE
   (F0 9F 8E AE). */
static void test_control_characters(void)
{
    static const char *const controls[] = {"\n",       "\x01",     "\x1f",    "\x7f",
                                           "\xc2\x80", "\xc2\x85", "\xc2\x9f"};
    static char buf[4096];
    char text[64];
    fled_writer w;
    size_t i, before;
    for (i = 0; i < sizeof controls / sizeof controls[0]; i++) {
        snprintf(text, sizeof text, "a%s", controls[i]);
        expect(fled_open(&w, buf, sizeof buf, text, HEADER, NULL) == FLED_BAD_ARG && refused(&w, "run_id"),
               "test_control_characters", "a run_id holding a control character is refused");
        snprintf(text, sizeof text, "{\"device\":\"%s\"}", controls[i]);
        expect(fled_open(&w, buf, sizeof buf, "w1", text, NULL) == FLED_BAD_ARG && refused(&w, "header_json"),
               "test_control_characters", "a header holding a control character is refused");
        expect(fled_open(&w, buf, sizeof buf, "w1", HEADER, text) == FLED_BAD_ARG && refused(&w, "static_json"),
               "test_control_characters", "a static line holding a control character is refused");
        fled_open(&w, buf, sizeof buf, "w1", HEADER, NULL);
        before = w.len;
        snprintf(text, sizeof text, "spot:a%s", controls[i]);
        expect(fled_row(&w, text, 0, "cpu", "a", 0, 1.0) == FLED_BAD_ARG && refused(&w, "segment") && w.len == before,
               "test_control_characters", "a segment holding a control character is refused and writes nothing");
    }
    expect(fled_open(&w, buf, sizeof buf, "w\xe2\x82\xac\xc2\xa0", HEADER,
                     "{\"scene\":\"\xe2\x82\xac\xc2\xa0\"}") == FLED_OK,
           "test_control_characters", "the euro sign and U+00A0 open");
    expect(fled_row(&w, "spot:\xe2\x82\xac", 0, "cpu", "a", 0, 1.0) == FLED_OK, "test_control_characters",
           "a segment holding the euro sign is taken");
    expect(fled_row(&w, "spot:\xc2\xa0", 0, "cpu", "a", 0, 1.0) == FLED_OK, "test_control_characters",
           "a segment holding U+00A0 is taken");
    expect(fled_row(&w, "spot:\xc3\x80", 0, "cpu", "a", 0, 1.0) == FLED_OK, "test_control_characters",
           "a segment holding U+00C0, second byte 80, is taken");
    expect(fled_row(&w, "spot:\xf0\x9f\x8e\xae", 0, "cpu", "a", 0, 1.0) == FLED_OK, "test_control_characters",
           "a segment holding U+1F3AE, second byte 9F, is taken");
}

int main(int argc, char **argv)
{
    test_drops();
    test_output_conforms(argc > 1 ? argv[1] : NULL);
    test_name_limit();
    test_part_limits();
    test_rounding();
    test_bad_values();
    test_consume_reuses();
    test_failed_open();
    test_escape_opens();
    test_hash_run_id();
    test_utf8();
    test_control_characters();
    test_escape_mends_utf8();
    test_refused_names_the_parameter();
    if (failures == 0)
        printf("test_writer: all tests passed\n");
    return failures == 0 ? 0 : 1;
}
