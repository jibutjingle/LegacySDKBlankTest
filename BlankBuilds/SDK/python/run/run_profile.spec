# -*- mode: python ; coding: utf-8 -*-
import os
block_cipher = None


run_profile_a = Analysis(['run_profile.pyw'],
             pathex=[SPECPATH],
             binaries=[],
             datas=[],
             hiddenimports=['tkinter',],
             hookspath=[],
             runtime_hooks=[],
             excludes=[],
             win_no_prefer_redirects=False,
             win_private_assemblies=False,
             cipher=block_cipher,
             noarchive=False)

progressbar_a = Analysis(['util\\progressbar.pyw'],
             pathex=[SPECPATH],
             binaries=[],
             datas=[],
             hiddenimports=[],
             hookspath=[],
             runtime_hooks=[],
             excludes=[],
             win_no_prefer_redirects=False,
             win_private_assemblies=False,
             cipher=block_cipher,
             noarchive=False)

MERGE( (run_profile_a, 'run_profile', 'run_profile'), (progressbar_a, 'progressbar', 'progressbar'))

run_profile_pyz = PYZ(run_profile_a.pure, run_profile_a.zipped_data,
             cipher=block_cipher)
run_profile_exe = EXE(run_profile_pyz,
          run_profile_a.scripts,
          [],
          exclude_binaries=True,
          name='run_profile',
          debug=False,
          bootloader_ignore_signals=False,
          strip=False,
          upx=True,
          console=False )
run_profile_coll = COLLECT(run_profile_exe,
               run_profile_a.binaries,
               run_profile_a.zipfiles,
               run_profile_a.datas,
               strip=False,
               upx=True,
               upx_exclude=[],
               name='run_profile')

progressbar_pyz = PYZ(progressbar_a.pure, progressbar_a.zipped_data,
             cipher=block_cipher)
progressbar_exe = EXE(progressbar_pyz,
          progressbar_a.scripts,
          [],
          exclude_binaries=True,
          name='progressbar',
          debug=False,
          bootloader_ignore_signals=False,
          strip=False,
          upx=True,
          console=False )
progressbar_coll = COLLECT(progressbar_exe,
               progressbar_a.binaries,
               progressbar_a.zipfiles,
               progressbar_a.datas,
               strip=False,
               upx=True,
               upx_exclude=[],
               name='progressbar')
