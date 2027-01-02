# Shared libraries: FREAK in C#

> `freak build --shared` turns a FREAK file into a `.dll` or `.so` that C#, Unity or C can load. This page is a complete C# program that calls FREAK.

It needs FREAK 0.17.0 or newer, on Windows or Linux, x64. macOS `.dylib`
files can't be built yet.

## A complete example

Put these three files in one folder. The library doesn't have to be called
`plugin`: [pick your own name](#the-name-of-the-library).

### `plugin.fk`

{{example:shared_plugin}}

A task is callable from outside when it has both `@extern_callback("C")` and
`launch`. C# calls it under its own name.

### `Program.cs`

```csharp
using System.Runtime.InteropServices;
using System.Text;

Console.WriteLine(Plugin.add(40, 2));
Console.WriteLine(Plugin.is_even(7));

float[] speeds = { 1f, 2f, 3f };
Plugin.scale_all(speeds, speeds.Length, 2f);
Console.WriteLine(string.Join(" ", speeds));

Console.WriteLine(Plugin.Greet("Takeru"));

Plugin.Tick onTick = left => Console.WriteLine($"{left}...");
Plugin.count_down(3, onTick);
GC.KeepAlive(onTick);

static class Plugin
{
    // Finds plugin.dll on Windows and libplugin.so on Linux.
    const string Library = "plugin";

    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    public static extern int add(int a, int b);

    // C# expects a 4-byte bool unless told otherwise; c_bool is one byte.
    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    [return: MarshalAs(UnmanagedType.I1)]
    public static extern bool is_even(int value);

    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    public static extern void scale_all([In, Out] float[] values, int count, float by);

    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    static extern int greet(byte[] name, int nameLength, [Out] byte[] output, int capacity);

    public static string Greet(string name)
    {
        byte[] input = Encoding.UTF8.GetBytes(name);
        byte[] output = new byte[256];
        int length = greet(input, input.Length, output, output.Length);
        if (length > output.Length)
        {
            output = new byte[length];
            greet(input, input.Length, output, output.Length);
        }
        return Encoding.UTF8.GetString(output, 0, length);
    }

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    public delegate void Tick(int left);

    [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
    public static extern void count_down(int from, Tick tick);
}
```

### `Demo.csproj`

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <PlatformTarget>x64</PlatformTarget>
  </PropertyGroup>
  <ItemGroup>
    <None Update="plugin.dll;libplugin.so" CopyToOutputDirectory="PreserveNewest" />
  </ItemGroup>
</Project>
```

The `None` line copies the library next to the C# program, which is where
`DllImport` looks for it. `net10.0` is the current long-term .NET. If you use
another version, write that one.

### Build and run

```sh
freak build plugin.fk --shared
dotnet run
```

The first command writes `plugin.dll` on Windows and `libplugin.so` on Linux,
next to `plugin.fk`. The program prints:

```text
42
False
2 4 6
Hello, Takeru!
3...
2...
1...
0...
```

After you change `plugin.fk`, run both commands again.

## The name of the library

The library is named after the `.fk` file. Nothing else decides it, so call it
what you like:

| You build | Windows | Linux |
|---|---|---|
| `plugin.fk` | `plugin.dll` | `libplugin.so` |
| `radar.fk` | `radar.dll` | `libradar.so` |

C# has to know the name too. To rename the example to `radar`, change these
three places:

1. The file: `radar.fk`, and `freak build radar.fk --shared`.
2. `Program.cs`: `const string Library = "radar";`. Leave out `lib`, `.dll` and
   `.so`, and the same line works on both systems.
3. `Demo.csproj`: `Update="radar.dll;libradar.so"`.

To keep the file's name and change only the library's, use `-o`:
`freak build plugin.fk --shared -o radar.dll` on Windows, or
`-o libradar.so` on Linux. Steps 2 and 3 stay the same.

Task names are separate from this. C# finds `add` because the task is called
`add`, whatever the library is called.

## Which types to use

Write the C type in every exported task. Plain `int` and `num` are refused
there.

| FREAK | C# | C |
|---|---|---|
| `c_int` | `int` | `int` |
| `c_uint` | `uint` | `unsigned int` |
| `c_isize` | `nint` | `intptr_t` |
| `c_float` | `float` | `float` |
| `c_double` | `double` | `double` |
| `c_uchar` | `byte` | `unsigned char` |
| `c_bool` | `bool` with `[MarshalAs(UnmanagedType.I1)]` | `bool` |
| `*mut c_float` | `float[]` | `float *` |
| `*const tiny` | `byte[]` | `const unsigned char *` |
| `extern [C] task(left: c_int) -> void` | a delegate | `void (*)(int)` |

`word`, `List` and shapes can't cross on their own:

- **Text** goes as UTF-8 bytes and a length. `text_from` and `text_into` above
  do both directions, so you can copy them.
- **A list of numbers** goes as an array and a count, like `scale_all`.
- **A shape** goes as its separate fields. A Unity `Vector3` is three `c_float`
  parameters, or a `float[]`.

A whole number that doesn't fit its C type ends the process instead of being
cut short. Floats round, as in C.

## Unity

> [!note]
> The library and the C# calls are tested with .NET on Linux and Windows. They
> have not been tried inside the Unity editor yet.

1. Build the library and put it in `Assets/Plugins/x86_64/`. Select it in Unity
   and check that the right platform is ticked.
2. Use the same `[DllImport]` lines in a script:

```csharp
using System.Runtime.InteropServices;
using UnityEngine;

public class FreakPlugin : MonoBehaviour
{
    [DllImport("plugin", CallingConvention = CallingConvention.Cdecl)]
    static extern int add(int a, int b);

    void Start() { Debug.Log(add(40, 2)); }
}
```

Unity keeps a library loaded until the editor closes. Close Unity before you
rebuild it, or give each build a new name with `-o` and use that name in
`DllImport` too.

With IL2CPP, a C# method that FREAK calls must be `static` and marked
`[AOT.MonoPInvokeCallback(typeof(Tick))]`.

## Things to know

- **A panic ends the whole process**, the C# program or the Unity editor
  included. An index out of range is a panic, so check what C# gives you before
  you use it.
- **Pointers from C# are only good during the call.** Copy what you want to
  keep.
- **Keep a delegate alive** while FREAK can call it. That is what
  `GC.KeepAlive` does in the example.
- Call the library from one thread at a time.
- `say` writes to standard output, which Unity's Console doesn't show. Pass in a
  C# method and call that instead, as `count_down` does.
- Only the file you build exports tasks. For a task in an imported file, write a
  small launched task in the main file that calls it.
- A task can't have a name the C library uses, such as `open`, `close` or
  `read`. Give it a prefix.

## When it does not work

| C# says | Cause |
|---|---|
| `DllNotFoundException` | The library isn't next to the program, or the name in `DllImport` isn't the file name without `lib` and the ending |
| `EntryPointNotFoundException` | The task is missing `launch` or `@extern_callback("C")`, or the name is spelled differently |
| `BadImageFormatException` | The C# program runs as 32-bit. Build it for x64 |

## Build options

`-o FILE` picks another place for the library. `--opt=N`, `--lto` and `-g` work
as they do for programs. See the [compiler CLI](cli.html). For the other
direction, FREAK calling a C library, see [extern & FFI](ffi.html).
