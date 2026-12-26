[app]
title = Лови шарики
package.name = catchgame
package.domain = com.migkolab
source.dir = .
source.include_exts = py,png,jpg,jpeg,json
version = 1.0
p4a.blacklist_requirements = lzma

requirements = python3,kivy==2.3.0,Cython==0.29.36

android.api = 33
android.minapi = 24
android.ndk_api = 24
android.ndk = 25b
android.archs = arm64-v8a,armeabi-v7a
android.build_tools_version = 37.0.0
android.skip_update = True
android.accept_sdk_license = True

p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
