<div align="center">
<h1>CORN</h1>
<picture>
<img alt="Corn" 
src="https://freesvg.org/img/1647959554corn-plant-clip-art.png"
width="50%">
</picture>
<h4>The Tree-Based Memory Management Programming Language</h4>
</div>

___



## 🌽 Why Corn?

Corn provides some unique features that keeps it lightweight but featureful:

- **Automatic Memory Cleanup:** Using `owned ptr` and `view ptr`, Corn can handle the heap on its own without heavy runtime checking.

- **Human-Forward Syntax:** Corn sticks to clear english words and recognizable symbols for its core features, making code feel much more natural to understand even without knowing the language

- **Has what you need, not what you don't:** Inspired by [Odin](https://odin-lang.org/), Corn's runtime and standard library provide you with data types you're most likely to use, such as Lists, Dictionaries, and others to come.

## 🌽 But why make Corn?

I love programming languages. My journey started with python, then went to Java, then C. I fell in love with C programming; practically bare metal while still being readable. Pointers, structs, all of the C-isms spoke to me. It felt like I was really understanding why people fell in love with programming.

Then I found Go, and my love grew once again. It felt like all of the reasons I fell in love with C, but with fixes for my various qualms of the language. multiple return types make errors much nicer to deal with, GC meant I didn't have to remember when or where I needed to free the heap, native git support for packages. Go has become one of my favorite languages to recreationally code in.

Corn is my love letter to the parts of programming I enjoy. I don't view it as the best language ever, or even a good language. I view it as me giving back to a field that has allowed me to create so much for so many. Will it ever become a properly usable language? Probably not, but that's not why I make things. I make them because they're fun.

## 🌽 How does one Corn?

WIP

## 🌽 What's in a Corn?

This GitHub holds the active development of the five main parts to get Corn running:

### [**Compiler**](./compiler/)

The software that can take your raw `.corn` files and transform them either directly into an executable, library, or our own `.husk` format for easy linking with other Corn projects. 

### [**Runtime**](./corn_rt/)

The barebones runtime features all Corn programs statically link against, written in NASM Assembly.

### [**Standard**](./corn_stdlib/)

The implementation of the Corn standard library to be compiled into a `.husk` file. 

### [**HUSK**](./husk/)

The definition of the `.husk` package file, alongside the CLI for installing and updating Corn packages.

### [**Installer**](./installer/)

The installer which combines all of these features and applies them to your computer. The latest version of the installer can be downloaded from the [releases page](https://github.com/12wdog/Corn/releases).