kubectl -n dev create secret generic mysql-root \
  --from-literal=MYSQL_ROOT_PASSWORD='CHANGE_ME_STRONG'

  #strong-Password123

kubectl apply -f mysql.yaml

kubectl -n dev get pods -l app=mysql
kubectl -n dev get svc mysql
kubectl -n dev describe pod -l app=mysql

kubectl -n dev logs deploy/mysql

kubectl -n dev port-forward svc/mysql 3306:3306

MYSQL_PWD=$(kubectl -n dev get secret mysql-root -o jsonpath='{.data.MYSQL_ROOT_PASSWORD}' | base64 -d)
mysql -h 127.0.0.1 -P 3306 -u root -p"$MYSQL_PWD"

kubectl -n dev delete -f mysql.yaml
kubectl -n dev delete secret mysql-root mysql-app
