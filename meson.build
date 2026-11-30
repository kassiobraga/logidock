project('logidock',
  version: '0.2.0',
  meson_version: '>= 0.62.0',
)

python = import('python')
py_inst = python.find_installation('python3')

app_id = 'io.github.kassiobraga.LogiDock'
pkgdatadir = join_paths(get_option('prefix'), get_option('datadir'), meson.project_name())

subdir('data')

install_subdir('logidock', install_dir: py_inst.get_install_dir())

conf = configuration_data()
conf.set('PYTHON', py_inst.full_path())
conf.set('VERSION', meson.project_version())
conf.set('APP_ID', app_id)

configure_file(
  input: 'bin/logidock.in',
  output: 'logidock',
  configuration: conf,
  install: true,
  install_dir: get_option('bindir'),
  install_mode: 'rwxr-xr-x',
)
