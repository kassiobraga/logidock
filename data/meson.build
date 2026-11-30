desktop_conf = configuration_data()
desktop_conf.set('APP_ID', app_id)

configure_file(
  input: 'io.github.kassiobraga.LogiDock.desktop.in',
  output: '@0@.desktop'.format(app_id),
  configuration: desktop_conf,
  install: true,
  install_dir: join_paths(get_option('datadir'), 'applications'),
)

configure_file(
  input: 'io.github.kassiobraga.LogiDock.metainfo.xml.in',
  output: '@0@.metainfo.xml'.format(app_id),
  configuration: desktop_conf,
  install: true,
  install_dir: join_paths(get_option('datadir'), 'metainfo'),
)

install_data(
  'icons/hicolor/scalable/apps/io.github.kassiobraga.LogiDock.svg',
  install_dir: join_paths(get_option('datadir'), 'icons', 'hicolor', 'scalable', 'apps'),
)
