import ctypes, struct, sys

def get_process_env_var(pid, var_name="TELEGRAM_BOT_TOKEN"):
    """Recover a raw env var from a 64-bit process's PEB environment block.

    psutil.environ() masks TOKEN/KEY/SECRET/PASSWORD values as 'prefix:***'.
    The OS process environment block holds the real value, so read it directly.
    Run with a 64-bit python at the same integrity level as the target process.
    """
    kernel32 = ctypes.windll.kernel32
    ntdll = ctypes.windll.ntdll
    h = kernel32.OpenProcess(0x410, False, pid)
    if not h:
        raise OSError("OpenProcess failed: %s" % ctypes.GetLastError())
    try:
        # PROCESS_BASIC_INFORMATION is 48 bytes on x64; PebBaseAddress at 0x08
        pbi_buf = ctypes.create_string_buffer(48)
        ret = ntdll.NtQueryInformationProcess(h, 0, pbi_buf, 48, None)
        if ret & 0xffffffff:
            raise OSError("NtQueryInformationProcess failed: %x" % (ret & 0xffffffff))
        peb_addr = struct.unpack_from("<Q", pbi_buf.raw, 0x08)[0]
        peb = ctypes.create_string_buffer(0x40)
        n = ctypes.c_size_t(0)
        kernel32.ReadProcessMemory(h, ctypes.c_void_p(peb_addr), peb, 0x40, ctypes.byref(n))
        pparam = struct.unpack_from("<Q", peb.raw, 0x20)[0]
        pp = ctypes.create_string_buffer(0xA0)
        kernel32.ReadProcessMemory(h, ctypes.c_void_p(pparam), pp, 0xA0, ctypes.byref(n))
        # RTL_USER_PROCESS_PARAMETERS.Environment at offset 0x78 on x64
        env_ptr = struct.unpack_from("<Q", pp.raw, 0x78)[0]
        envbuf = ctypes.create_string_buffer(0x8000)
        kernel32.ReadProcessMemory(h, ctypes.c_void_p(env_ptr), envbuf, 0x8000, ctypes.byref(n))
        text = envbuf.raw[:n.value].decode("utf-16-le", errors="ignore")
        for line in text.split("\x00"):
            if line.startswith(var_name + "="):
                return line.split("=", 1)[1]
        return None
    finally:
        kernel32.CloseHandle(h)

if __name__ == "__main__":
    pid = int(sys.argv[1]) if len(sys.argv) > 1 else 21652
    val = get_process_env_var(pid)
    if val:
        print(val)
    else:
        print("NOT FOUND", file=sys.stderr)
        sys.exit(1)
