#define _UNICODE
#include <windows.h>
#include <wchar.h>

// Launch only the bundled interpreter and our entry point, even when the
// user's working directory, PATH and system Python are unrelated.
static wchar_t root[32768], exe[32768], command[32768];
int WINAPI wWinMain(HINSTANCE current, HINSTANCE prev, PWSTR args, int show) {
    DWORD n = GetModuleFileNameW(NULL, root, 32768);
    if (!n || n >= 32768 || !wcsrchr(root,L'\\')) return 1;
    *wcsrchr(root,L'\\') = 0;
    int test = wcscmp(args, L"--self-test") == 0;
    if (swprintf(exe,32768,L"%ls\\_internal\\pythonw.exe",root)<0 ||
        swprintf(command,32768,L"\"%ls\" -I -B \"%ls\\_internal\\start.py\"%ls",exe,root,
                 test ? L" --self-test" : L"")<0) return 2;
    STARTUPINFOW si = {0}; si.cb=sizeof(si);
    PROCESS_INFORMATION process = {0};
    if (!CreateProcessW(exe,command,NULL,NULL,FALSE,0,NULL,root,&si,&process)) {
        if (!test) MessageBoxW(NULL,L"Extract the complete ZIP first. Keep _internal next to MapPoint.exe.",L"MapPoint",MB_ICONERROR);
        return 3;
    }
    CloseHandle(process.hThread);
    DWORD code=4;
    if (WaitForSingleObject(process.hProcess,INFINITE)==WAIT_OBJECT_0)
        GetExitCodeProcess(process.hProcess,&code);
    CloseHandle(process.hProcess);
    return (int)code;
}
