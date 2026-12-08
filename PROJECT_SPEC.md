# Project Specification: DumbJuice python program install helper

## 1. Project overview

DumbJuice is a convenience package that allows you to bundle your developed python program with install instructions for python and the required libraries into one executable install file. 
The package also contains a convenience feature to turn .png files into .ico files. 

## 2. Technology stack

- Python
- nsis

## 3. Main user workflow

There are two user types, Developer, End user

Developer should be able to 

1. Create a windows .exe (nsis) installer for their program using a single command which bundles their program together with python install instructions and requirements. 
    - a setup dumbjice.conf needs to be defined with needed details
    - any python requirements needs to be defined in a requirements.txt file
2. A solution for handling dependencies that aren't available through pip or other python esque methods needs to be there (e.g ffmpeg).
3. Test the install on their own device
4. get a distributable exe file


End user should be able to 

1. Click installer to get the program installed. 
2. Get a desktop shortcut.

## 4. User interface

Developer has a CLI command which builds the installer from the project folder. 


## 5. Architecture

Python install instructions needs to look for existing python installations (of the right version) and if found create a venv using that. 
If no python of the right version can be found, downloads and installs python in the DumbJuice main folder (DumbJuice/python). 

All associated programs and files for the end user should be stored under [main drive]/DumbJuice/

The python install (if not already present on the system) should be in 
[main drive]/DumbJuice/python/x.x.x 
Where x i version numbers. (note, python installer will silenty fail if it tries to install a python verion with lower minor verion than an existing python install)

The developers program should be placed under 
[main drive]/DumbJuice/Programs/[program name]

This folder should contain
appfolder (where the developers code is placed)
venv (virtual environment)
program windows shorcuts (normal and debug version)-


