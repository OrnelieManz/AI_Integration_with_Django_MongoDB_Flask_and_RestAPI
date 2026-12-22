FROM node:18.12.1-bullseye-slim

RUN npm install -g npm@9.1.3

ADD package.json .
ADD app.js .
ADD review.js .
ADD dealership.js .
ADD connection.js .
ADD seed-dealerships.js .
ADD data/dealerships.json ./data/dealerships.json
RUN npm install

EXPOSE 3030

CMD [ "node", "app.js" ]
