//! Minimal Win32 surface and a dependency-free inline hook.
#![allow(non_snake_case)]
use core::ffi::c_void;
use std::path::PathBuf;

extern "system" {
    fn GetModuleHandleW(name: *const u16) -> *mut u8;
    fn GetModuleHandleA(name: *const u8) -> *mut u8;
    fn GetModuleHandleExW(flags: u32, addr: *const c_void, out: *mut *mut u8) -> i32;
    fn GetModuleFileNameW(module: *mut u8, buf: *mut u16, len: u32) -> u32;
    fn GetProcAddress(module: *mut u8, name: *const u8) -> *mut c_void;
    fn VirtualAlloc(addr: *mut c_void, size: usize, kind: u32, prot: u32) -> *mut u8;
    fn VirtualProtect(addr: *mut c_void, size: usize, prot: u32, old: *mut u32) -> i32;
    fn FlushInstructionCache(process: *mut c_void, addr: *const c_void, size: usize) -> i32;
    fn GetCurrentProcess() -> *mut c_void;
    fn VirtualQuery(addr: *const c_void, info: *mut MemInfo, len: usize) -> usize;
    fn RtlCaptureStackBackTrace(skip: u32, n: u32, frames: *mut *mut c_void, hash: *mut u32) -> u16;
    fn GetProcessHeap() -> *mut c_void;
    fn HeapValidate(heap: *mut c_void, flags: u32, mem: *const c_void) -> i32;
    fn HeapAlloc(heap: *mut c_void, flags: u32, size: usize) -> *mut u8;
    fn HeapFree(heap: *mut c_void, flags: u32, mem: *mut c_void) -> i32;
}

/// Return addresses on the current stack that lie in the exe, as RVAs (dev trace: which game code drew a text).
pub fn exe_callers(n: usize) -> Vec<usize> {
    let mut f = [core::ptr::null_mut(); 24];
    let got = unsafe { RtlCaptureStackBackTrace(1, 24, f.as_mut_ptr(), core::ptr::null_mut()) } as usize;
    let base = exe_base() as usize;
    let end = base + 0x0400_0000; // shortcut: exe image assumed < 64 MB (DF is ~30 MB)
    f[..got].iter().map(|&a| a as usize).filter(|&a| a > base && a < end).map(|a| a - base).take(n).collect()
}

/// The game code that called the hook, as an RVA (0 when not found). Runs per draw call, so the stack walk is
/// kept to a few frames: the hook's own frames and then the game's call.
pub fn exe_caller() -> usize {
    let mut f = [core::ptr::null_mut(); 6];
    let got = unsafe { RtlCaptureStackBackTrace(1, 6, f.as_mut_ptr(), core::ptr::null_mut()) } as usize;
    let base = exe_base() as usize;
    f[..got].iter().map(|&a| a as usize).find(|&a| a > base && a < base + 0x0400_0000).map_or(0, |a| a - base)
}

/// True when `p` starts a live block of the process heap (the game's `operator new` allocates there): a freed
/// block or an address inside a block is not one.
pub fn heap_block(p: usize) -> bool {
    p != 0 && unsafe { HeapValidate(GetProcessHeap(), 0, p as *const c_void) != 0 }
}

/// Zeroed block from the process heap, which the game's `operator delete` can free. Null when out of memory.
pub fn game_alloc(n: usize) -> *mut u8 {
    unsafe { HeapAlloc(GetProcessHeap(), 8, n) } // 8 = HEAP_ZERO_MEMORY
}

/// Frees a process heap block (one the game or `game_alloc` allocated).
pub fn game_free(p: *mut u8) {
    unsafe {
        HeapFree(GetProcessHeap(), 0, p.cast());
    }
}

/// MEMORY_BASIC_INFORMATION (x64).
#[repr(C)]
struct MemInfo {
    base: usize,
    alloc_base: usize,
    alloc_protect: u32,
    partition: u32,
    size: usize,
    state: u32,
    protect: u32,
    kind: u32,
    pad: u32,
}

/// True when every page of `addr..addr+len` is committed and readable (a freed large buffer is not).
pub fn readable(addr: usize, len: usize) -> bool {
    let (mut at, end) = (addr, addr.saturating_add(len));
    while at < end {
        let mut m = MemInfo { base: 0, alloc_base: 0, alloc_protect: 0, partition: 0, size: 0, state: 0, protect: 0, kind: 0, pad: 0 };
        let got = unsafe { VirtualQuery(at as *const c_void, &mut m, core::mem::size_of::<MemInfo>()) };
        // 0x1000 = MEM_COMMIT; 0x66 = the readable page protections; 0x100 = PAGE_GUARD
        if got == 0 || m.state != 0x1000 || m.protect & 0x66 == 0 || m.protect & 0x100 != 0 || m.size == 0 {
            return false;
        }
        at = m.base + m.size;
    }
    addr != 0
}

/// Overwrites one pointer in a read-only section (an import slot).
pub unsafe fn write_ptr(slot: *mut usize, value: usize) -> bool {
    let mut old = 0u32;
    if VirtualProtect(slot as *mut c_void, 8, 0x04, &mut old) == 0 {
        return false;
    }
    *slot = value;
    VirtualProtect(slot as *mut c_void, 8, old, &mut old);
    true
}

const PAGE_EXECUTE_READWRITE: u32 = 0x40;
const MEM_COMMIT_RESERVE: u32 = 0x3000;

/// Base address of the game executable.
pub fn exe_base() -> *mut u8 {
    unsafe { GetModuleHandleW(core::ptr::null()) }
}

/// TimeDateStamp from the PE header of a loaded module.
pub unsafe fn pe_timestamp(base: *const u8) -> u32 {
    let nt = base.add(*(base.add(0x3C) as *const u32) as usize);
    *(nt.add(8) as *const u32)
}

/// The .text section of a loaded module: (rva, size).
pub unsafe fn text_section(base: *const u8) -> Option<(usize, usize)> {
    let nt = base.add(*(base.add(0x3C) as *const u32) as usize);
    let sections = *(nt.add(6) as *const u16) as usize;
    let first = nt.add(24 + *(nt.add(20) as *const u16) as usize);
    (0..sections).map(|i| first.add(i * 40)).find(|s| core::slice::from_raw_parts(*s, 6) == b".text\0").map(|s| {
        (*(s.add(12) as *const u32) as usize, *(s.add(8) as *const u32) as usize)
    })
}

/// Folder that contains this DLL.
pub fn dll_dir() -> PathBuf {
    use std::os::windows::ffi::OsStringExt;
    unsafe {
        let mut module = core::ptr::null_mut();
        // 4 = GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS
        GetModuleHandleExW(4, dll_dir as *const c_void, &mut module);
        let mut buf = [0u16; 1024];
        let n = GetModuleFileNameW(module, buf.as_mut_ptr(), buf.len() as u32) as usize;
        let mut p = PathBuf::from(std::ffi::OsString::from_wide(&buf[..n]));
        p.pop();
        p
    }
}

/// Exported function of an already loaded DLL. Names must be NUL-terminated.
pub unsafe fn proc_addr(dll: &[u8], name: &[u8]) -> *mut c_void {
    let module = GetModuleHandleA(dll.as_ptr());
    if module.is_null() {
        return core::ptr::null_mut();
    }
    GetProcAddress(module, name.as_ptr())
}

/// Writes `bytes` over the game's code at `at` (whole instructions the caller verified); false if not writable.
pub unsafe fn write_code(at: *mut u8, bytes: &[u8]) -> bool {
    let mut old = 0u32;
    if VirtualProtect(at as *mut c_void, bytes.len(), PAGE_EXECUTE_READWRITE, &mut old) == 0 {
        return false;
    }
    at.copy_from_nonoverlapping(bytes.as_ptr(), bytes.len());
    FlushInstructionCache(GetCurrentProcess(), at as *const c_void, bytes.len());
    VirtualProtect(at as *mut c_void, bytes.len(), old, &mut old);
    true
}

/// One executable page within rel32 reach of the game image, for relays and trampolines.
pub unsafe fn alloc_near(base: usize) -> Option<*mut u8> {
    (1..0x4000usize).find_map(|i| {
        let p = VirtualAlloc(
            base.checked_sub(i * 0x10000)? as *mut c_void,
            0x1000,
            MEM_COMMIT_RESERVE,
            PAGE_EXECUTE_READWRITE,
        );
        (!p.is_null()).then_some(p)
    })
}

/// `jmp [rip+0]` + absolute address.
unsafe fn write_abs_jmp(at: *mut u8, to: usize) -> *mut u8 {
    at.copy_from_nonoverlapping([0xFFu8, 0x25, 0, 0, 0, 0].as_ptr(), 6);
    (at.add(6) as *mut usize).write_unaligned(to);
    at.add(14)
}

pub struct HookSpec {
    pub name: &'static str,
    pub rva: usize,
    /// First bytes of the function: whole instructions, >= 5 bytes, position independent.
    /// They are verified before patching and relocated into the trampoline.
    pub prologue: &'static [u8],
    pub detour: usize,
}

/// Installs all hooks or none. `publish` gets the trampoline (call-original) address of each spec before any
/// function is patched, so a detour never runs without its original.
pub unsafe fn install_hooks(specs: &[HookSpec], publish: impl FnOnce(&[usize])) -> Result<(), String> {
    let base = exe_base() as usize;
    for s in specs {
        let actual = core::slice::from_raw_parts((base.wrapping_add(s.rva)) as *const u8, s.prologue.len());
        if actual != s.prologue {
            return Err(format!("{}: unexpected code at rva {:#x}: {:02x?}", s.name, s.rva, actual));
        }
    }
    let page = alloc_near(base).ok_or("no free memory near the game image")?;
    let mut cursor = page;
    let (mut relays, mut trampolines, mut olds) = (Vec::new(), Vec::new(), Vec::new());
    for s in specs {
        let target = (base.wrapping_add(s.rva)) as *mut u8;
        let n = s.prologue.len();
        relays.push(cursor);
        cursor = write_abs_jmp(cursor, s.detour);
        trampolines.push(cursor as usize);
        cursor.copy_from_nonoverlapping(target, n);
        cursor = write_abs_jmp(cursor.add(n), target as usize + n);
        let mut old = 0u32;
        if VirtualProtect(target as *mut c_void, n, PAGE_EXECUTE_READWRITE, &mut old) == 0 {
            // nothing is patched yet: put back the protections already changed
            for (s, old) in specs.iter().zip(&olds) {
                VirtualProtect((base.wrapping_add(s.rva)) as *mut c_void, s.prologue.len(), *old, &mut 0);
            }
            return Err(format!("{}: VirtualProtect failed", s.name));
        }
        olds.push(old);
    }
    publish(&trampolines);
    for (s, relay) in specs.iter().zip(relays) {
        let target = (base.wrapping_add(s.rva)) as *mut u8;
        let n = s.prologue.len();
        let rel = (relay as isize - (target as isize + 5)) as i32;
        target.write(0xE9);
        (target.add(1) as *mut i32).write_unaligned(rel);
        for i in 5..n {
            target.add(i).write(0x90);
        }
        FlushInstructionCache(GetCurrentProcess(), target as *const c_void, n);
    }
    // protections go back only after every write, in reverse: two hooks on one page share its protection, and the
    // second "old" is the first one's PAGE_EXECUTE_READWRITE (restoring in order made the page read-only mid-patch)
    for (s, old) in specs.iter().zip(olds).rev() {
        VirtualProtect((base.wrapping_add(s.rva)) as *mut c_void, s.prologue.len(), old, &mut 0);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    extern "C" fn nop() {}

    /// addst, addst_top and addst_flag share one page of the game (0xAF3000): every hook on a shared read-only page
    /// must be written (the 2026-11-21 build crashed at start writing the second one)
    #[test]
    fn hooks_on_one_page() {
        unsafe {
            let page = VirtualAlloc(core::ptr::null_mut(), 0x1000, MEM_COMMIT_RESERVE, PAGE_EXECUTE_READWRITE);
            assert!(!page.is_null());
            let pro: &'static [u8] = &[0x48, 0x89, 0x5C, 0x24, 0x18];
            let base = exe_base() as usize;
            let specs: Vec<HookSpec> = [0x310usize, 0x400, 0x4E0].iter().map(|&o| {
                page.add(o).copy_from_nonoverlapping(pro.as_ptr(), pro.len());
                HookSpec { name: "t", rva: (page as usize + o).wrapping_sub(base), prologue: pro, detour: nop as *const () as usize }
            }).collect();
            assert!(VirtualProtect(page as *mut c_void, 0x1000, 0x20, &mut 0) != 0); // PAGE_EXECUTE_READ
            let mut got = Vec::new();
            assert_eq!(install_hooks(&specs, |t| got = t.to_vec()), Ok(()));
            assert_eq!(got.len(), 3);
            for o in [0x310usize, 0x400, 0x4E0] {
                assert_eq!(*page.add(o), 0xE9);
            }
        }
    }
}