# A separate cluster that only reads the frozen copy of the archive and archives nowhere.
apiVersion: barmancloud.cnpg.io/v1
kind: ObjectStore
metadata: {name: @NAME@-store, namespace: l08}
spec:
  configuration:
    destinationPath: s3://frozen/
    endpointURL: http://store.l08.svc:9000
    s3Credentials:
      accessKeyId: {name: store-keys, key: ACCESS_KEY_ID}
      secretAccessKey: {name: store-keys, key: ACCESS_SECRET_KEY}
    wal: {compression: gzip, maxParallel: 1}
    data: {compression: gzip, jobs: 2}
---
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata: {name: @NAME@, namespace: l08}
spec:
  instances: 1
  imageName: docker.io/lab/postgresql:18.7
  imagePullPolicy: Never
  storage: {storageClass: local-path, size: 20Gi}
  resources: {requests: {cpu: 100m, memory: 512Mi}, limits: {memory: 2Gi}}
  bootstrap: {recovery: {source: origin, database: app, owner: app, secret: {name: app-login}}}
  postgresql: {parameters: {max_connections: "300", shared_buffers: 512MB, effective_cache_size: 1536MB}}
  externalClusters:
  - name: origin
    plugin:
      name: barman-cloud.cloudnative-pg.io
      parameters: {barmanObjectName: @NAME@-store, serverName: @SRC@}
