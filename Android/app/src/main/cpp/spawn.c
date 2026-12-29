// Runs one bundled program (ffmpeg or ffprobe) with chosen descriptors inherited:
// fds[i] becomes the child's fd 3 + i, stdout goes to out_fd, stderr is kept (last 8 KiB).
#include <errno.h>
#include <fcntl.h>
#include <jni.h>
#include <poll.h>
#include <signal.h>
#include <spawn.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define TAIL 8192

static pid_t child = 0;
static char tail[TAIL + 1];
static size_t tail_len = 0;

static void keep(const char *buf, size_t n) {
    if (n >= TAIL) { memcpy(tail, buf + n - TAIL, TAIL); tail_len = TAIL; return; }
    if (tail_len + n > TAIL) {
        size_t drop = tail_len + n - TAIL;
        memmove(tail, tail + drop, tail_len - drop);
        tail_len -= drop;
    }
    memcpy(tail + tail_len, buf, n);
    tail_len += n;
}

static char **strings(JNIEnv *env, jobjectArray array) {
    jsize n = (*env)->GetArrayLength(env, array);
    char **out = calloc((size_t)n + 1, sizeof(char *));
    for (jsize i = 0; i < n; i++) {
        jstring s = (jstring)(*env)->GetObjectArrayElement(env, array, i);
        const char *c = (*env)->GetStringUTFChars(env, s, NULL);
        out[i] = strdup(c);
        (*env)->ReleaseStringUTFChars(env, s, c);
        (*env)->DeleteLocalRef(env, s);
    }
    return out;
}

static void release(char **list) {
    for (char **p = list; *p; p++) free(*p);
    free(list);
}

static long long now_ms(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (long long)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

JNIEXPORT jintArray JNICALL
Java_io_github_prodataman_aidirector_render_Spawn_run(JNIEnv *env, jclass cls, jobjectArray jargv,
        jobjectArray jenvp, jintArray jfds, jint out_fd, jlong timeout_ms) {
    (void)cls;
    char **argv = strings(env, jargv);
    char **envp = strings(env, jenvp);
    jsize nfds = (*env)->GetArrayLength(env, jfds);
    jint *fds = (*env)->GetIntArrayElements(env, jfds, NULL);
    int result[2] = {-1, 0};
    int err[2] = {-1, -1};
    int high[64];
    int nhigh = 0;
    tail_len = 0;

    posix_spawn_file_actions_t actions;
    posix_spawn_file_actions_init(&actions);
    if (nfds > 64 || pipe2(err, O_CLOEXEC) != 0) goto done;
    // Move every source above the targets first so dup2(src, 3 + i) never clobbers a later source.
    for (jsize i = 0; i < nfds; i++) {
        high[nhigh] = fcntl(fds[i], F_DUPFD_CLOEXEC, 100);
        if (high[nhigh] < 0) goto done;
        nhigh++;
    }
    int devnull = open("/dev/null", O_RDONLY | O_CLOEXEC);
    if (devnull >= 0) posix_spawn_file_actions_adddup2(&actions, devnull, 0);
    posix_spawn_file_actions_adddup2(&actions, out_fd >= 0 ? out_fd : devnull, 1);
    posix_spawn_file_actions_adddup2(&actions, err[1], 2);
    for (int i = 0; i < nhigh; i++) posix_spawn_file_actions_adddup2(&actions, high[i], 3 + i);

    pid_t pid;
    int rc = posix_spawn(&pid, argv[0], &actions, NULL, argv, envp);
    if (devnull >= 0) close(devnull);
    close(err[1]); err[1] = -1;
    if (rc != 0) {
        const char *msg = strerror(rc);
        keep(msg, strlen(msg));
        goto done;
    }
    __atomic_store_n(&child, pid, __ATOMIC_SEQ_CST);

    long long deadline = now_ms() + timeout_ms;
    int status = 0;
    int open_pipe = 1;
    int killed = 0;
    for (;;) {
        if (open_pipe) {
            struct pollfd p = {err[0], POLLIN, 0};
            if (poll(&p, 1, 50) > 0) {
                char buf[4096];
                ssize_t n = read(err[0], buf, sizeof buf);
                if (n > 0) keep(buf, (size_t)n); else open_pipe = 0;
            }
        } else {
            usleep(50000);
        }
        pid_t w = waitpid(pid, &status, WNOHANG);
        if (w == pid) break;
        if (w < 0 && errno != EINTR) break;
        if (!killed && now_ms() > deadline) {
            killed = 1;
            kill(pid, SIGKILL);
            const char *msg = "\nTimed out";
            keep(msg, strlen(msg));
        }
    }
    __atomic_store_n(&child, 0, __ATOMIC_SEQ_CST);
    // Drain whatever stderr is left.
    char buf[4096];
    ssize_t n;
    fcntl(err[0], F_SETFL, O_NONBLOCK);
    while ((n = read(err[0], buf, sizeof buf)) > 0) keep(buf, (size_t)n);
    if (WIFEXITED(status)) { result[0] = WEXITSTATUS(status); }
    else if (WIFSIGNALED(status)) { result[0] = -1; result[1] = WTERMSIG(status); }

done:
    posix_spawn_file_actions_destroy(&actions);
    for (int i = 0; i < nhigh; i++) close(high[i]);
    if (err[0] >= 0) close(err[0]);
    if (err[1] >= 0) close(err[1]);
    (*env)->ReleaseIntArrayElements(env, jfds, fds, JNI_ABORT);
    release(argv);
    release(envp);
    jintArray out = (*env)->NewIntArray(env, 2);
    (*env)->SetIntArrayRegion(env, out, 0, 2, result);
    return out;
}

JNIEXPORT void JNICALL
Java_io_github_prodataman_aidirector_render_Spawn_cancel(JNIEnv *env, jclass cls) {
    (void)env; (void)cls;
    pid_t pid = __atomic_load_n(&child, __ATOMIC_SEQ_CST);
    if (pid > 0) kill(pid, SIGKILL);
}

JNIEXPORT jstring JNICALL
Java_io_github_prodataman_aidirector_render_Spawn_lastError(JNIEnv *env, jclass cls) {
    (void)cls;
    // Keep only valid UTF-8-ish bytes: NewStringUTF rejects malformed input on some versions.
    char copy[TAIL + 1];
    size_t j = 0;
    for (size_t i = 0; i < tail_len; i++) {
        unsigned char c = (unsigned char)tail[i];
        copy[j++] = (c >= 0x20 && c < 0x7f) || c == '\n' || c == '\t' ? (char)c : '?';
    }
    copy[j] = 0;
    return (*env)->NewStringUTF(env, copy);
}
